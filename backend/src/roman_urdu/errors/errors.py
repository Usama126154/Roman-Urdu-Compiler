"""Compiler error types for the Roman Urdu compiler."""

from __future__ import annotations

from typing import Optional


class RomanUrduError(Exception):
    """Base class for all Roman Urdu compiler errors."""

    kind = "error"

    def __init__(
        self,
        message: str,
        line: Optional[int] = None,
        column: Optional[int] = None,
    ) -> None:
        self.message = message
        self.line = line
        self.column = column
        super().__init__(self._format())

    def _format(self) -> str:
        if self.line is not None and self.column is not None:
            return f"{self.kind}: {self.message} (line {self.line}, column {self.column})"
        return f"{self.kind}: {self.message}"


class LexicalError(RomanUrduError):
    """Raised when the lexer encounters invalid source code."""

    kind = "LexicalError"


class ParseError(RomanUrduError):
    """Raised when the parser encounters invalid syntax."""

    kind = "ParseError"


class SemanticError(RomanUrduError):
    """Raised (or collected) when the semantic analyzer finds invalid code."""

    kind = "SemanticError"


class RomanUrduRuntimeError(RomanUrduError):
    """Raised when the interpreter hits an error while executing TAC.

    Carries the ``line``/``column`` of the originating TAC instruction.
    """

    kind = "RomanUrduRuntimeError"
