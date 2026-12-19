"""Intermediate representation: three-address code (TAC).

Phase 4 provides the TAC generator (AST -> flat three-address instructions)
in :mod:`roman_urdu.ir.generator` and the instruction set in
:mod:`roman_urdu.ir.instructions`. The interpreter is a later phase.
"""

from .generator import TACGenerator, generate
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

__all__ = [
    "Opcode",
    "Const",
    "Var",
    "Temp",
    "Label",
    "FunctionRef",
    "TypeRef",
    "Instruction",
    "TACFunction",
    "TACProgram",
    "TACGenerator",
    "generate",
]
