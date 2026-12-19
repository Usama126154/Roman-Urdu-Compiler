"""Token types and token representation for the Roman Urdu lexer."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional, Union

from .. import keywords as _kw


class TokenType(Enum):
    """All token categories produced by the lexer."""

    # --- Keywords (18) ---
    KW_ADAD = auto()
    KW_JUMLA = auto()
    KW_HARF = auto()
    KW_KHALI = auto()
    KW_AGAR = auto()
    KW_WARNA_AGAR = auto()
    KW_WARNA = auto()
    KW_DOHRAO = auto()
    KW_GINTI = auto()
    KW_LO = auto()
    KW_DIKHAO = auto()
    KW_KAAM = auto()
    KW_WAPAS = auto()
    KW_SHURU = auto()
    KW_KHATAM = auto()
    KW_AUR = auto()
    KW_YA = auto()
    KW_NAHI = auto()

    # --- Literals ---
    INT = auto()
    STRING = auto()
    CHAR = auto()

    # --- Identifier ---
    IDENTIFIER = auto()

    # --- Operators ---
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    ASSIGN = auto()
    EQ = auto()
    NEQ = auto()
    LT = auto()
    GT = auto()
    LTE = auto()
    GTE = auto()

    # --- Punctuation ---
    LBRACKET = auto()
    RBRACKET = auto()
    LPAREN = auto()
    RPAREN = auto()
    COMMA = auto()
    SEMICOLON = auto()

    # --- Special ---
    EOF = auto()


# Keyword text -> TokenType. Built from keywords.py so that the keyword
# definitions remain the single source of truth.
KEYWORD_MAP = {
    _kw.TYPE_ADAD: TokenType.KW_ADAD,
    _kw.TYPE_JUMLA: TokenType.KW_JUMLA,
    _kw.TYPE_HARF: TokenType.KW_HARF,
    _kw.TYPE_KHALI: TokenType.KW_KHALI,
    _kw.KW_AGAR: TokenType.KW_AGAR,
    _kw.KW_WARNA_AGAR: TokenType.KW_WARNA_AGAR,
    _kw.KW_WARNA: TokenType.KW_WARNA,
    _kw.KW_DOHRAO: TokenType.KW_DOHRAO,
    _kw.KW_GINTI: TokenType.KW_GINTI,
    _kw.KW_LO: TokenType.KW_LO,
    _kw.KW_DIKHAO: TokenType.KW_DIKHAO,
    _kw.KW_KAAM: TokenType.KW_KAAM,
    _kw.KW_WAPAS: TokenType.KW_WAPAS,
    _kw.KW_SHURU: TokenType.KW_SHURU,
    _kw.KW_KHATAM: TokenType.KW_KHATAM,
    _kw.OP_AUR: TokenType.KW_AUR,
    _kw.OP_YA: TokenType.KW_YA,
    _kw.OP_NAHI: TokenType.KW_NAHI,
}


@dataclass(frozen=True)
class Token:
    """A single lexical token."""

    type: TokenType
    lexeme: str
    literal: Optional[Union[int, str]]
    line: int
    column: int

    def __repr__(self) -> str:
        return (
            f"Token({self.type.name}, {self.lexeme!r}, "
            f"line={self.line}, column={self.column})"
        )
