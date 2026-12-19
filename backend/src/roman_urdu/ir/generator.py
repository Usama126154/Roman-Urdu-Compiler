"""Three-address code (TAC) generator for the Roman Urdu compiler.

The generator walks the AST produced by :mod:`roman_urdu.parser` and emits a
flat, three-address IR (:mod:`roman_urdu.ir.instructions`) suitable for a
separate interpreter.

It assumes the program has already passed semantic analysis
(:mod:`roman_urdu.semantic`): a strictly valid AST requires no new error type.
Impossible AST states raise :class:`TypeError` (a compiler bug, not a user
error).

Design notes:

* Every declaration receives a **unique** IR variable name (``x``, ``x_2`` ...),
  so lexical shadowing is resolved at compile time and the interpreter needs no
  runtime scope bookkeeping.
* Variables are resolved with a scope stack that mirrors the semantic analyzer
  exactly (function parameter scope, nested ``[ ]`` body scopes, and a
  dedicated ``ginti`` loop scope).
* Expression operands are generated in **left-to-right** order, preserving the
  AST's operator precedence and evaluation order.
* ``aur``/``ya`` use **eager** evaluation: both operands are always generated.
* Temporaries (``t1``, ``t2`` ...) and labels (``L1``, ``L2`` ...) use global
  monotonic counters.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .. import keywords as kw
from ..ast import nodes as ast
from .instructions import (
    Const,
    FunctionRef,
    Instruction,
    Label,
    Opcode,
    TACFunction,
    TACProgram,
    Temp,
    TypeRef,
    Var,
)

_T_ADAD = kw.TYPE_ADAD
_T_JUMLA = kw.TYPE_JUMLA
_T_HARF = kw.TYPE_HARF
_T_KHALI = kw.TYPE_KHALI

# ``+`` is resolved specially (ADD vs CONCAT), so it is not listed here.
_BINARY_CODES = {
    "-": Opcode.SUB,
    "*": Opcode.MUL,
    "/": Opcode.DIV,
    "%": Opcode.MOD,
    "==": Opcode.EQ,
    "!=": Opcode.NE,
    "<": Opcode.LT,
    ">": Opcode.GT,
    "<=": Opcode.LE,
    ">=": Opcode.GE,
    kw.OP_AUR: Opcode.AND,
    kw.OP_YA: Opcode.OR,
}

_UNARY_CODES = {
    "-": Opcode.NEG,
    kw.OP_NAHI: Opcode.NOT,
}


class TACGenerator:
    """Generates three-address code from a semantically valid AST."""

    def __init__(self) -> None:
        self._temp_count = 0
        self._label_count = 0
        self._var_names: Dict[str, int] = {}
        self._scopes: List[Dict[str, Tuple[Var, str]]] = []
        self._return_types: Dict[str, str] = {}
        self._instructions: List[Instruction] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def generate(self, program: ast.Program) -> TACProgram:
        self._return_types = {
            fn.name: fn.return_type for fn in program.functions
        }
        functions: Dict[str, TACFunction] = {}
        for fn in program.functions:
            functions[fn.name] = self._gen_function(fn)
        main = self._gen_main(program.main)
        return TACProgram(main=main, functions=functions)

    # ------------------------------------------------------------------
    # Counters, scopes and names
    # ------------------------------------------------------------------
    def _new_temp(self) -> Temp:
        self._temp_count += 1
        return Temp(f"t{self._temp_count}")

    def _new_label(self) -> Label:
        self._label_count += 1
        return Label(f"L{self._label_count}")

    def _emit(
        self,
        op: Opcode,
        dest: Optional[object],
        arg1: Optional[object],
        arg2: Optional[object],
        node: ast.Node,
    ) -> None:
        self._instructions.append(
            Instruction(op, dest, arg1, arg2, node.line, node.column)
        )

    def _unique_name(self, name: str) -> str:
        count = self._var_names.get(name, 0) + 1
        self._var_names[name] = count
        return name if count == 1 else f"{name}_{count}"

    def _push_scope(self) -> None:
        self._scopes.append({})

    def _pop_scope(self) -> None:
        self._scopes.pop()

    def _declare(self, name: str, type_name: str) -> Var:
        var = Var(self._unique_name(name))
        self._scopes[-1][name] = (var, type_name)
        return var

    def _resolve(self, name: str) -> Optional[Tuple[Var, str]]:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    # ------------------------------------------------------------------
    # Functions
    # ------------------------------------------------------------------
    def _gen_function(self, fn: ast.FunctionDef) -> TACFunction:
        self._instructions = []
        self._push_scope()  # parameter scope
        params = [self._declare(p.name, p.param_type) for p in fn.params]
        self._gen_block(fn.body)  # the body is a nested scope
        self._pop_scope()
        return TACFunction(fn.name, params, fn.return_type, self._instructions)

    def _gen_main(self, block: ast.Block) -> TACFunction:
        self._instructions = []
        self._gen_block(block)
        return TACFunction("main", [], _T_KHALI, self._instructions)

    # ------------------------------------------------------------------
    # Blocks and statements
    # ------------------------------------------------------------------
    def _gen_block(self, block: ast.Block) -> None:
        self._push_scope()
        for statement in block.statements:
            self._gen_statement(statement)
        self._pop_scope()

    def _gen_statement(self, stmt: ast.Statement) -> None:
        if isinstance(stmt, ast.VarDecl):
            self._gen_var_decl(stmt)
        elif isinstance(stmt, ast.Assignment):
            self._gen_assignment(stmt)
        elif isinstance(stmt, ast.OutputStmt):
            self._gen_output(stmt)
        elif isinstance(stmt, ast.IfStmt):
            self._gen_if(stmt)
        elif isinstance(stmt, ast.WhileStmt):
            self._gen_while(stmt)
        elif isinstance(stmt, ast.ForStmt):
            self._gen_for(stmt)
        elif isinstance(stmt, ast.ReturnStmt):
            self._gen_return(stmt)
        elif isinstance(stmt, ast.CallStmt):
            self._gen_call(stmt.call, stmt, as_statement=True)
        else:
            raise TypeError(f"unknown statement node: {type(stmt).__name__}")

    def _gen_var_decl(self, decl: ast.VarDecl) -> None:
        var = self._declare(decl.name, decl.var_type)
        self._gen_assignment_value(var, decl.var_type, decl.value, decl)

    def _gen_assignment(self, assign: ast.Assignment) -> None:
        binding = self._resolve(assign.name)
        if binding is None:
            raise TypeError(f"unresolved variable {assign.name!r}")
        var, type_name = binding
        self._gen_assignment_value(var, type_name, assign.value, assign)

    def _gen_assignment_value(
        self,
        var: Var,
        target_type: str,
        value: ast.Expr,
        node: ast.Node,
    ) -> None:
        if isinstance(value, ast.Input):
            self._emit(
                Opcode.INPUT,
                var,
                Const(value.prompt),
                TypeRef(target_type),
                value,
            )
            return
        operand, _ = self._gen_expr(value)
        self._emit(Opcode.ASSIGN, var, operand, None, node)

    def _gen_output(self, stmt: ast.OutputStmt) -> None:
        operand, _ = self._gen_expr(stmt.value)
        self._emit(Opcode.PRINT, None, operand, None, stmt)

    def _gen_return(self, stmt: ast.ReturnStmt) -> None:
        if stmt.value is None:
            self._emit(Opcode.RETURN, None, None, None, stmt)
            return
        operand, _ = self._gen_expr(stmt.value)
        self._emit(Opcode.RETURN, None, operand, None, stmt)

    # ------------------------------------------------------------------
    # Control flow
    # ------------------------------------------------------------------
    def _gen_if(self, stmt: ast.IfStmt) -> None:
        # One false-target per clause (then + each elif), then the end label.
        false_labels = [self._new_label() for _ in range(1 + len(stmt.elifs))]
        end = self._new_label()

        cond, _ = self._gen_expr(stmt.condition)
        self._emit(Opcode.IF_FALSE, None, cond, false_labels[0], stmt.condition)
        self._gen_block(stmt.then_block)
        self._emit(Opcode.GOTO, None, end, None, stmt)

        for index, (elif_condition, block) in enumerate(stmt.elifs):
            self._emit(Opcode.LABEL, None, false_labels[index], None, stmt)
            elif_cond, _ = self._gen_expr(elif_condition)
            self._emit(
                Opcode.IF_FALSE,
                None,
                elif_cond,
                false_labels[index + 1],
                elif_condition,
            )
            self._gen_block(block)
            self._emit(Opcode.GOTO, None, end, None, stmt)

        self._emit(Opcode.LABEL, None, false_labels[-1], None, stmt)
        if stmt.else_block is not None:
            self._gen_block(stmt.else_block)
        self._emit(Opcode.LABEL, None, end, None, stmt)

    def _gen_while(self, stmt: ast.WhileStmt) -> None:
        start = self._new_label()
        end = self._new_label()
        self._emit(Opcode.LABEL, None, start, None, stmt)
        cond, _ = self._gen_expr(stmt.condition)
        self._emit(Opcode.IF_FALSE, None, cond, end, stmt.condition)
        self._gen_block(stmt.body)
        self._emit(Opcode.GOTO, None, start, None, stmt)
        self._emit(Opcode.LABEL, None, end, None, stmt)

    def _gen_for(self, stmt: ast.ForStmt) -> None:
        # ``ginti`` has a dedicated loop scope (init/condition/update/body).
        self._push_scope()
        self._gen_statement(stmt.init)
        start = self._new_label()
        end = self._new_label()
        self._emit(Opcode.LABEL, None, start, None, stmt)
        cond, _ = self._gen_expr(stmt.condition)
        self._emit(Opcode.IF_FALSE, None, cond, end, stmt.condition)
        self._gen_block(stmt.body)
        self._gen_statement(stmt.update)
        self._emit(Opcode.GOTO, None, start, None, stmt)
        self._emit(Opcode.LABEL, None, end, None, stmt)
        self._pop_scope()

    # ------------------------------------------------------------------
    # Expressions
    # ------------------------------------------------------------------
    def _gen_expr(self, expr: ast.Expr) -> Tuple[
        Optional[object], str
    ]:
        if isinstance(expr, ast.IntLiteral):
            return Const(expr.value), _T_ADAD
        if isinstance(expr, ast.StringLiteral):
            return Const(expr.value), _T_JUMLA
        if isinstance(expr, ast.CharLiteral):
            return Const(expr.value), _T_HARF
        if isinstance(expr, ast.Identifier):
            binding = self._resolve(expr.name)
            if binding is None:
                raise TypeError(f"unresolved variable {expr.name!r}")
            var, type_name = binding
            return var, type_name
        if isinstance(expr, ast.Unary):
            return self._gen_unary(expr)
        if isinstance(expr, ast.Binary):
            return self._gen_binary(expr)
        if isinstance(expr, ast.Call):
            dest = self._gen_call(expr, expr, as_statement=False)
            return dest, self._return_types.get(expr.name, _T_ADAD)
        raise TypeError(f"unknown expression node: {type(expr).__name__}")

    def _gen_unary(self, expr: ast.Unary) -> Tuple[object, str]:
        operand, _ = self._gen_expr(expr.operand)
        dest = self._new_temp()
        self._emit(_UNARY_CODES[expr.op], dest, operand, None, expr)
        return dest, _T_ADAD

    def _gen_binary(self, expr: ast.Binary) -> Tuple[object, str]:
        left, left_type = self._gen_expr(expr.left)
        right, right_type = self._gen_expr(expr.right)
        dest = self._new_temp()

        if expr.op == "+":
            if left_type == _T_JUMLA or right_type == _T_JUMLA:
                op = Opcode.CONCAT
            else:
                op = Opcode.ADD
        else:
            op = _BINARY_CODES[expr.op]

        self._emit(op, dest, left, right, expr)
        return dest, _result_type(expr.op, left_type, right_type)

    def _gen_call(
        self,
        call: ast.Call,
        node: ast.Node,
        *,
        as_statement: bool,
    ) -> Optional[Temp]:
        for arg in call.args:
            operand, _ = self._gen_expr(arg)
            self._emit(Opcode.PARAM, None, operand, None, arg)
        if as_statement:
            self._emit(
                Opcode.CALL, None, FunctionRef(call.name), Const(len(call.args)), node
            )
            return None
        dest = self._new_temp()
        self._emit(
            Opcode.CALL, dest, FunctionRef(call.name), Const(len(call.args)), node
        )
        return dest


def _result_type(op: str, left_type: str, right_type: str) -> str:
    """Static result type of a binary operation (for ``ADD`` vs ``CONCAT``)."""
    if op == "+":
        if left_type == _T_ADAD and right_type == _T_ADAD:
            return _T_ADAD
        return _T_JUMLA
    # arithmetic, comparison and logical operators all yield an adad
    return _T_ADAD


def generate(program: ast.Program) -> TACProgram:
    """Generate three-address code for a semantically valid program."""
    return TACGenerator().generate(program)
