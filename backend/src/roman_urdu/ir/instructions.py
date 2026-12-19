"""Three-address code (TAC) instruction set for the Roman Urdu compiler.

The IR is a flat, three-address form produced by
:mod:`roman_urdu.ir.generator`. Operands are typed so the future interpreter
can dispatch unambiguously. Function and type metadata use dedicated operand
kinds (:class:`FunctionRef`, :class:`TypeRef`) and are never encoded as
source-language :class:`Const` literals.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Union

__all__ = [
    "Opcode",
    "Const",
    "Var",
    "Temp",
    "Label",
    "FunctionRef",
    "TypeRef",
    "Operand",
    "Instruction",
    "TACFunction",
    "TACProgram",
]


class Opcode(Enum):
    """The set of TAC opcodes."""

    # data movement
    ASSIGN = "assign"
    # integer arithmetic (both operands adad)
    ADD = "add"
    SUB = "sub"
    MUL = "mul"
    DIV = "div"
    MOD = "mod"
    # string concatenation (at least one operand jumla)
    CONCAT = "concat"
    # unary
    NEG = "neg"
    NOT = "not"
    # comparison (result is adad: 1 or 0)
    EQ = "eq"
    NE = "ne"
    LT = "lt"
    GT = "gt"
    LE = "le"
    GE = "ge"
    # logical (result is adad: 1 or 0)
    AND = "and"
    OR = "or"
    # input / output
    INPUT = "input"
    PRINT = "print"
    # functions
    PARAM = "param"
    CALL = "call"
    RETURN = "return"
    # control flow
    LABEL = "label"
    GOTO = "goto"
    IF_FALSE = "if_false"


# ---------------------------------------------------------------------------
# Operands
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Const:
    """A source-language literal value (int, str or char)."""

    value: object


@dataclass(frozen=True)
class Var:
    """A source variable resolved to a unique IR name."""

    name: str


@dataclass(frozen=True)
class Temp:
    """A compiler-generated temporary (``t1``, ``t2`` ...)."""

    name: str


@dataclass(frozen=True)
class Label:
    """A jump target (``L1``, ``L2`` ...)."""

    name: str


@dataclass(frozen=True)
class FunctionRef:
    """A callee name used only by ``CALL`` (never a source literal)."""

    name: str


@dataclass(frozen=True)
class TypeRef:
    """A type name used only by ``INPUT`` (never a source literal)."""

    name: str


Operand = Union[Const, Var, Temp, Label, FunctionRef, TypeRef]

_BINARY_SYMBOLS = {
    Opcode.ADD: "+",
    Opcode.SUB: "-",
    Opcode.MUL: "*",
    Opcode.DIV: "/",
    Opcode.MOD: "%",
    Opcode.CONCAT: "#",
    Opcode.EQ: "==",
    Opcode.NE: "!=",
    Opcode.LT: "<",
    Opcode.GT: ">",
    Opcode.LE: "<=",
    Opcode.GE: ">=",
    Opcode.AND: "aur",
    Opcode.OR: "ya",
}


def _operand_text(operand: Optional[Operand]) -> str:
    if operand is None:
        return ""
    if isinstance(operand, Const):
        value = operand.value
        if isinstance(value, str):
            return f'"{value}"'
        return str(value)
    return operand.name


# ---------------------------------------------------------------------------
# Instructions and containers
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Instruction:
    """A single three-address instruction.

    ``dest`` is the written operand (``Var``/``Temp``) or ``None`` for an
    instruction that produces no value. ``arg1``/``arg2`` are operands; a
    ``CALL`` uses ``FunctionRef`` plus a ``Const`` argument count, and an
    ``INPUT`` uses a ``Const`` prompt plus a ``TypeRef``. ``line``/``column``
    are copied from the originating AST node.
    """

    op: Opcode
    dest: Optional[Union[Var, Temp]] = None
    arg1: Optional[Operand] = None
    arg2: Optional[Operand] = None
    line: int = 0
    column: int = 0

    def __str__(self) -> str:
        op = self.op
        if op is Opcode.LABEL:
            return f"{self.arg1.name}:"
        if op is Opcode.GOTO:
            return f"goto {self.arg1.name}"
        if op is Opcode.IF_FALSE:
            return f"ifFalse {_operand_text(self.arg1)} goto {self.arg2.name}"
        if op is Opcode.PRINT:
            return f"print {_operand_text(self.arg1)}"
        if op is Opcode.PARAM:
            return f"param {_operand_text(self.arg1)}"
        if op is Opcode.RETURN:
            if self.arg1 is None:
                return "return"
            return f"return {_operand_text(self.arg1)}"
        if op is Opcode.INPUT:
            return (
                f"{_operand_text(self.dest)} = input "
                f"{_operand_text(self.arg1)} : {_operand_text(self.arg2)}"
            )
        if op is Opcode.CALL:
            lhs = f"{_operand_text(self.dest)} = " if self.dest is not None else ""
            return f"{lhs}call {self.arg1.name}, {_operand_text(self.arg2)}"
        if op is Opcode.ASSIGN:
            return f"{_operand_text(self.dest)} = {_operand_text(self.arg1)}"
        if op is Opcode.NEG:
            return f"{_operand_text(self.dest)} = -{_operand_text(self.arg1)}"
        if op is Opcode.NOT:
            return f"{_operand_text(self.dest)} = !{_operand_text(self.arg1)}"
        if op in _BINARY_SYMBOLS:
            return (
                f"{_operand_text(self.dest)} = {_operand_text(self.arg1)} "
                f"{_BINARY_SYMBOLS[op]} {_operand_text(self.arg2)}"
            )
        return (
            f"{op.value} {_operand_text(self.dest)} "
            f"{_operand_text(self.arg1)} {_operand_text(self.arg2)}"
        )


@dataclass
class TACFunction:
    """A compiled function: its signature and its instruction list."""

    name: str
    params: List[Var] = field(default_factory=list)
    return_type: str = "khali"
    instructions: List[Instruction] = field(default_factory=list)


@dataclass
class TACProgram:
    """A whole program: the ``main`` function plus a table of functions."""

    main: TACFunction
    functions: Dict[str, TACFunction] = field(default_factory=dict)
