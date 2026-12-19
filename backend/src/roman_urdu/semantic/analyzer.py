"""Semantic analyzer for the Roman Urdu language.

The analyzer walks the AST produced by :mod:`roman_urdu.parser`, builds
symbol tables, performs type checking and return-path analysis, and collects
**all** semantic errors (it never stops at the first one).

It performs no lexical or syntactic analysis of its own.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .. import keywords as kw
from ..ast import nodes as ast
from ..errors.errors import SemanticError
from .symbols import FunctionSymbol, Symbol, SymbolTable

# Type names are the keyword strings from keywords.py (single source of truth).
_T_ADAD = kw.TYPE_ADAD
_T_JUMLA = kw.TYPE_JUMLA
_T_HARF = kw.TYPE_HARF
_T_KHALI = kw.TYPE_KHALI

# Internal sentinel used to suppress cascading errors. It is NOT a language
# type; it only means "this sub-expression was already reported as invalid".
_UNKNOWN = "<unknown>"

_VALUE_TYPES = (_T_ADAD, _T_JUMLA, _T_HARF)

_COMPARISON_OPS = ("==", "!=", "<", ">", "<=", ">=")
_ARITHMETIC_OPS = ("-", "*", "/", "%")


@dataclass
class SemanticResult:
    """The outcome of semantic analysis."""

    errors: List[SemanticError] = field(default_factory=list)
    functions: Dict[str, FunctionSymbol] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


class SemanticAnalyzer:
    """Type checker and scope/return-path verifier for a parsed program."""

    def __init__(self) -> None:
        self.errors: List[SemanticError] = []
        self.functions: Dict[str, FunctionSymbol] = {}
        self.symbols = SymbolTable()
        self._current_function: Optional[FunctionSymbol] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def analyze(self, program: ast.Program) -> SemanticResult:
        for fn in program.functions:
            self._check_function(fn)
        self._current_function = None
        self._check_block(program.main)
        return SemanticResult(errors=self.errors, functions=self.functions)

    # ------------------------------------------------------------------
    # Error helpers
    # ------------------------------------------------------------------
    def _error(self, node: ast.Node, message: str) -> None:
        self.errors.append(SemanticError(message, node.line, node.column))

    # ------------------------------------------------------------------
    # Functions
    # ------------------------------------------------------------------
    def _check_function(self, fn: ast.FunctionDef) -> None:
        symbol = FunctionSymbol(
            name=fn.name,
            return_type=fn.return_type,
            params=tuple((p.name, p.param_type) for p in fn.params),
            line=fn.line,
            column=fn.column,
        )
        # Register immediately so the function can call itself (self-recursion),
        # while only previously defined functions remain visible.
        if fn.name in self.functions:
            self._error(fn, f"function '{fn.name}' is already defined")
        else:
            self.functions[fn.name] = symbol

        self.symbols.push()
        seen_params: set = set()
        for param in fn.params:
            if param.name in seen_params:
                self._error(param, f"parameter '{param.name}' is already defined")
            else:
                seen_params.add(param.name)
            self.symbols.declare(
                Symbol(param.name, param.param_type, param.line, param.column)
            )

        previous = self._current_function
        self._current_function = symbol
        self._check_block(fn.body)
        self._current_function = previous
        self.symbols.pop()

        if fn.return_type != _T_KHALI and not self._block_always_returns(fn.body):
            self._error(
                fn,
                f"function '{fn.name}' may not return a value of type "
                f"'{fn.return_type}' on all paths",
            )

    # ------------------------------------------------------------------
    # Blocks and statements
    # ------------------------------------------------------------------
    def _check_block(self, block: ast.Block) -> None:
        """Check a ``[ ]`` block, which introduces a new scope."""
        self.symbols.push()
        for statement in block.statements:
            self._check_statement(statement)
        self.symbols.pop()

    def _check_statement(self, stmt: ast.Statement) -> None:
        if isinstance(stmt, ast.VarDecl):
            self._check_var_decl(stmt)
        elif isinstance(stmt, ast.Assignment):
            self._check_assignment(stmt)
        elif isinstance(stmt, ast.OutputStmt):
            self._check_output(stmt)
        elif isinstance(stmt, ast.IfStmt):
            self._check_if(stmt)
        elif isinstance(stmt, ast.WhileStmt):
            self._check_while(stmt)
        elif isinstance(stmt, ast.ForStmt):
            self._check_for(stmt)
        elif isinstance(stmt, ast.ReturnStmt):
            self._check_return(stmt)
        elif isinstance(stmt, ast.CallStmt):
            self._check_call(stmt.call, as_statement=True)
        else:
            raise TypeError(f"unknown statement node: {type(stmt).__name__}")

    def _check_var_decl(self, decl: ast.VarDecl) -> None:
        declared = decl.var_type
        value_type = self._check_initializer(decl.value, declared)
        if value_type != _UNKNOWN and value_type != declared:
            self._error(
                decl.value,
                f"cannot initialize a '{declared}' variable with a value of "
                f"type '{value_type}'",
            )
        if not self.symbols.declare(
            Symbol(decl.name, declared, decl.line, decl.column)
        ):
            self._error(
                decl, f"variable '{decl.name}' is already declared in this scope"
            )

    def _check_assignment(self, assign: ast.Assignment) -> None:
        symbol = self.symbols.lookup(assign.name)
        if symbol is None:
            self._error(assign, f"undefined variable '{assign.name}'")
            if not isinstance(assign.value, ast.Input):
                self._check_expr(assign.value)
            return
        value_type = self._check_initializer(assign.value, symbol.type)
        if value_type != _UNKNOWN and value_type != symbol.type:
            self._error(
                assign.value,
                f"cannot assign a value of type '{value_type}' to a "
                f"'{symbol.type}' variable",
            )

    def _check_output(self, stmt: ast.OutputStmt) -> None:
        value_type = self._check_expr(stmt.value)
        if value_type != _UNKNOWN and value_type not in _VALUE_TYPES:
            self._error(
                stmt.value,
                f"'dikhao' cannot print a value of type '{value_type}'",
            )

    def _check_if(self, stmt: ast.IfStmt) -> None:
        self._require_adad(stmt.condition, "'agar' condition")
        self._check_block(stmt.then_block)
        for condition, block in stmt.elifs:
            self._require_adad(condition, "'warna_agar' condition")
            self._check_block(block)
        if stmt.else_block is not None:
            self._check_block(stmt.else_block)

    def _check_while(self, stmt: ast.WhileStmt) -> None:
        self._require_adad(stmt.condition, "'dohrao' condition")
        self._check_block(stmt.body)

    def _check_for(self, stmt: ast.ForStmt) -> None:
        # ``ginti`` introduces its own loop scope (init/condition/update/body).
        self.symbols.push()
        self._check_statement(stmt.init)
        self._require_adad(stmt.condition, "'ginti' condition")
        self._check_assignment(stmt.update)
        self._check_block(stmt.body)
        self.symbols.pop()

    def _check_return(self, stmt: ast.ReturnStmt) -> None:
        fn = self._current_function
        if fn is None:
            self._error(stmt, "'wapas' is only allowed inside a function")
            if stmt.value is not None:
                self._check_expr(stmt.value)
            return
        if fn.return_type == _T_KHALI:
            if stmt.value is not None:
                self._error(
                    stmt, f"'khali' function '{fn.name}' cannot return a value"
                )
                self._check_expr(stmt.value)
            return
        if stmt.value is None:
            self._error(
                stmt,
                f"function '{fn.name}' must return a value of type "
                f"'{fn.return_type}'",
            )
            return
        value_type = self._check_expr(stmt.value)
        if value_type != _UNKNOWN and value_type != fn.return_type:
            self._error(
                stmt.value,
                f"cannot return a value of type '{value_type}' from a function "
                f"returning '{fn.return_type}'",
            )

    # ------------------------------------------------------------------
    # Initializers (declarations / assignments) - the only place ``lo`` is legal
    # ------------------------------------------------------------------
    def _check_initializer(self, value: ast.Expr, target_type: str) -> str:
        if isinstance(value, ast.Input):
            # lo(...) adopts the target variable's declared type.
            return target_type
        return self._check_expr(value)

    # ------------------------------------------------------------------
    # Expressions
    # ------------------------------------------------------------------
    def _check_expr(self, expr: ast.Expr) -> str:
        if isinstance(expr, ast.IntLiteral):
            return _T_ADAD
        if isinstance(expr, ast.StringLiteral):
            return _T_JUMLA
        if isinstance(expr, ast.CharLiteral):
            return _T_HARF
        if isinstance(expr, ast.Identifier):
            symbol = self.symbols.lookup(expr.name)
            if symbol is None:
                self._error(expr, f"undefined variable '{expr.name}'")
                return _UNKNOWN
            return symbol.type
        if isinstance(expr, ast.Input):
            self._error(
                expr,
                "'lo(...)' is only allowed as a declaration initializer or a "
                "direct assignment value",
            )
            return _UNKNOWN
        if isinstance(expr, ast.Unary):
            return self._check_unary(expr)
        if isinstance(expr, ast.Binary):
            return self._check_binary(expr)
        if isinstance(expr, ast.Call):
            return self._check_call(expr, as_statement=False)
        raise TypeError(f"unknown expression node: {type(expr).__name__}")

    def _check_unary(self, expr: ast.Unary) -> str:
        operand_type = self._check_expr(expr.operand)
        if operand_type == _UNKNOWN:
            return _UNKNOWN
        if operand_type != _T_ADAD:
            self._error(
                expr,
                f"operator '{expr.op}' requires an 'adad' operand, "
                f"got '{operand_type}'",
            )
            return _UNKNOWN
        return _T_ADAD

    def _check_binary(self, expr: ast.Binary) -> str:
        left = self._check_expr(expr.left)
        right = self._check_expr(expr.right)
        op = expr.op

        if op == "+":
            return self._check_plus(expr, left, right)
        if op in _ARITHMETIC_OPS:
            return self._check_arithmetic(expr, left, right)
        if op in _COMPARISON_OPS:
            return self._check_comparison(expr, left, right)
        if op in (kw.OP_AUR, kw.OP_YA):
            return self._check_logical(expr, left, right)
        raise TypeError(f"unknown operator: {op!r}")

    def _check_plus(self, expr: ast.Binary, left: str, right: str) -> str:
        if left == _UNKNOWN or right == _UNKNOWN:
            return _UNKNOWN
        # integer addition
        if left == _T_ADAD and right == _T_ADAD:
            return _T_ADAD
        # string concatenation (jumla on either side, the other non-khali)
        if left == _T_JUMLA and right in _VALUE_TYPES:
            return _T_JUMLA
        if right == _T_JUMLA and left in _VALUE_TYPES:
            return _T_JUMLA
        self._error(
            expr, f"operator '+' is not defined for '{left}' and '{right}'"
        )
        return _UNKNOWN

    def _check_arithmetic(self, expr: ast.Binary, left: str, right: str) -> str:
        if left == _UNKNOWN or right == _UNKNOWN:
            return _UNKNOWN
        if left != _T_ADAD or right != _T_ADAD:
            self._error(
                expr,
                f"operator '{expr.op}' requires 'adad' operands, "
                f"got '{left}' and '{right}'",
            )
            return _UNKNOWN
        return _T_ADAD

    def _check_comparison(self, expr: ast.Binary, left: str, right: str) -> str:
        if left == _UNKNOWN or right == _UNKNOWN:
            return _UNKNOWN
        if left != right:
            self._error(
                expr,
                f"operator '{expr.op}' requires operands of the same type, "
                f"got '{left}' and '{right}'",
            )
            return _UNKNOWN
        if left not in _VALUE_TYPES:
            self._error(
                expr, f"operator '{expr.op}' is not defined for '{left}' operands"
            )
            return _UNKNOWN
        return _T_ADAD

    def _check_logical(self, expr: ast.Binary, left: str, right: str) -> str:
        if left == _UNKNOWN or right == _UNKNOWN:
            return _UNKNOWN
        if left != _T_ADAD or right != _T_ADAD:
            self._error(
                expr,
                f"operator '{expr.op}' requires 'adad' operands, "
                f"got '{left}' and '{right}'",
            )
            return _UNKNOWN
        return _T_ADAD

    def _check_call(self, call: ast.Call, *, as_statement: bool) -> str:
        symbol = self.functions.get(call.name)
        if symbol is None:
            self._error(call, f"undefined function '{call.name}'")
            for arg in call.args:
                self._check_expr(arg)
            return _UNKNOWN

        if len(call.args) != symbol.arity:
            self._error(
                call,
                f"function '{call.name}' expects {symbol.arity} argument(s), "
                f"got {len(call.args)}",
            )
        for index, arg in enumerate(call.args):
            arg_type = self._check_expr(arg)
            if index < symbol.arity:
                expected = symbol.param_type(index)
                if arg_type != _UNKNOWN and arg_type != expected:
                    self._error(
                        arg,
                        f"argument {index + 1} of '{call.name}' must be of type "
                        f"'{expected}', got '{arg_type}'",
                    )

        if symbol.return_type == _T_KHALI and not as_statement:
            self._error(
                call, f"'khali' function '{call.name}' cannot be used as a value"
            )
            return _UNKNOWN
        return symbol.return_type

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _require_adad(self, expr: ast.Expr, context: str) -> None:
        expr_type = self._check_expr(expr)
        if expr_type != _UNKNOWN and expr_type != _T_ADAD:
            self._error(
                expr, f"{context} must be of type 'adad', got '{expr_type}'"
            )

    # ------------------------------------------------------------------
    # Return-path analysis
    # ------------------------------------------------------------------
    def _block_always_returns(self, block: ast.Block) -> bool:
        return any(
            self._statement_guarantees_return(s) for s in block.statements
        )

    def _statement_guarantees_return(self, stmt: ast.Statement) -> bool:
        if isinstance(stmt, ast.ReturnStmt):
            return True
        if isinstance(stmt, ast.IfStmt):
            if stmt.else_block is None:
                return False
            if not self._block_always_returns(stmt.then_block):
                return False
            for _condition, block in stmt.elifs:
                if not self._block_always_returns(block):
                    return False
            return self._block_always_returns(stmt.else_block)
        # loops may execute zero times, so they never guarantee a return
        return False


def analyze(program: ast.Program) -> SemanticResult:
    """Convenience helper: run semantic analysis over a parsed program."""
    return SemanticAnalyzer().analyze(program)
