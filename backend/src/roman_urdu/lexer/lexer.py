"""Hand-written, single-pass lexer for the Roman Urdu language."""

from __future__ import annotations

from typing import List, Optional, Union

from ..errors.errors import LexicalError
from .token import KEYWORD_MAP, Token, TokenType

_EOF_SENTINEL = "\0"
_WHITESPACE = " \t\r\n"
_DIGITS = "0123456789"
_LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
_UPPERCASE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class Lexer:
    """Converts Roman Urdu source code into a list of tokens."""

    def __init__(self, source: str) -> None:
        # Silently drop a single leading UTF-8 BOM if present.
        if source and source[0] == "\ufeff":
            source = source[1:]
        self.source = source
        self.length = len(source)
        self.current = 0
        # 1-based line/column of the next character to be read.
        self.line = 1
        self.column = 1
        # Start position of the token currently being scanned.
        self.start = 0
        self.start_line = 1
        self.start_column = 1

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def tokenize(self) -> List[Token]:
        """Return the full token list, terminated by a single EOF token."""
        tokens: List[Token] = []
        while True:
            token = self.next_token()
            tokens.append(token)
            if token.type is TokenType.EOF:
                return tokens

    def next_token(self) -> Token:
        """Scan and return the next token."""
        self._skip_trivia()
        self.start = self.current
        self.start_line = self.line
        self.start_column = self.column

        if self._at_end():
            return self._make_token(TokenType.EOF)

        ch = self._peek()
        if ch in _DIGITS:
            return self._scan_number()
        if self._is_ident_start(ch):
            return self._scan_identifier()
        if ch == '"':
            return self._scan_string()
        if ch == "'":
            return self._scan_char()
        return self._scan_operator_or_punctuation()

    # ------------------------------------------------------------------
    # Character helpers
    # ------------------------------------------------------------------
    def _at_end(self) -> bool:
        return self.current >= self.length

    def _peek(self) -> str:
        return _EOF_SENTINEL if self._at_end() else self.source[self.current]

    def _peek_next(self) -> str:
        nxt = self.current + 1
        return _EOF_SENTINEL if nxt >= self.length else self.source[nxt]

    def _advance(self) -> str:
        """Consume the current character and update line/column tracking."""
        ch = self.source[self.current]
        self.current += 1
        if ch == "\r":
            # CRLF is counted as a single newline; the LF handles the count.
            if not (self.current < self.length and self.source[self.current] == "\n"):
                self.line += 1
                self.column = 1
        elif ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    @staticmethod
    def _is_ident_start(ch: str) -> bool:
        return ch in _LOWERCASE or ch in _UPPERCASE or ch == "_"

    @staticmethod
    def _is_ident_char(ch: str) -> bool:
        return (
            ch in _LOWERCASE
            or ch in _UPPERCASE
            or ch in _DIGITS
            or ch == "_"
        )

    # ------------------------------------------------------------------
    # Trivia (whitespace and comments)
    # ------------------------------------------------------------------
    def _skip_trivia(self) -> None:
        while not self._at_end():
            ch = self._peek()
            if ch in _WHITESPACE:
                self._advance()
            elif ch == "/" and self._peek_next() == "/":
                self._skip_line_comment()
            elif ch == "/" and self._peek_next() == "*":
                self._skip_block_comment()
            else:
                break

    def _skip_line_comment(self) -> None:
        # Consume up to (but not including) the line terminator or EOF.
        while not self._at_end() and self._peek() not in "\r\n":
            self._advance()

    def _skip_block_comment(self) -> None:
        start_line, start_column = self.line, self.column
        self._advance()  # '/'
        self._advance()  # '*'
        while not self._at_end():
            if self._peek() == "*" and self._peek_next() == "/":
                self._advance()  # '*'
                self._advance()  # '/'
                return
            self._advance()
        raise LexicalError(
            "Unterminated block comment", start_line, start_column
        )

    # ------------------------------------------------------------------
    # Scanners
    # ------------------------------------------------------------------
    def _scan_number(self) -> Token:
        while not self._at_end() and self._peek() in _DIGITS:
            self._advance()
        lexeme = self.source[self.start : self.current]
        return self._make_token(TokenType.INT, int(lexeme))

    def _scan_identifier(self) -> Token:
        while not self._at_end() and self._is_ident_char(self._peek()):
            self._advance()
        lexeme = self.source[self.start : self.current]
        token_type = KEYWORD_MAP.get(lexeme, TokenType.IDENTIFIER)
        return self._make_token(token_type)

    def _scan_string(self) -> Token:
        self._advance()  # opening quote
        while not self._at_end():
            ch = self._peek()
            if ch == '"':
                self._advance()  # closing quote
                literal = self.source[self.start + 1 : self.current - 1]
                return self._make_token(TokenType.STRING, literal)
            if ch in "\r\n":
                break
            self._advance()
        raise LexicalError(
            "Unterminated string literal", self.start_line, self.start_column
        )

    def _scan_char(self) -> Token:
        self._advance()  # opening quote
        if self._at_end():
            raise LexicalError(
                "Unterminated character literal",
                self.start_line,
                self.start_column,
            )
        ch = self._advance()
        if ch in "\r\n":
            raise LexicalError(
                "Unterminated character literal",
                self.start_line,
                self.start_column,
            )
        if ch == "'":
            raise LexicalError(
                "Empty character literal", self.start_line, self.start_column
            )
        if self._at_end():
            raise LexicalError(
                "Unterminated character literal",
                self.start_line,
                self.start_column,
            )
        if self._peek() != "'":
            raise LexicalError(
                "Character literal must contain exactly one character",
                self.start_line,
                self.start_column,
            )
        self._advance()  # closing quote
        return self._make_token(TokenType.CHAR, ch)

    def _scan_operator_or_punctuation(self) -> Token:
        ch = self._advance()

        if ch == "=":
            if self._peek() == "=":
                self._advance()
                return self._make_token(TokenType.EQ)
            return self._make_token(TokenType.ASSIGN)
        if ch == "!":
            if self._peek() == "=":
                self._advance()
                return self._make_token(TokenType.NEQ)
            raise LexicalError(
                "Unexpected character '!'", self.start_line, self.start_column
            )
        if ch == "<":
            if self._peek() == "=":
                self._advance()
                return self._make_token(TokenType.LTE)
            return self._make_token(TokenType.LT)
        if ch == ">":
            if self._peek() == "=":
                self._advance()
                return self._make_token(TokenType.GTE)
            return self._make_token(TokenType.GT)

        single = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "%": TokenType.PERCENT,
            "[": TokenType.LBRACKET,
            "]": TokenType.RBRACKET,
            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,
            ",": TokenType.COMMA,
            ";": TokenType.SEMICOLON,
        }
        if ch in single:
            return self._make_token(single[ch])

        raise LexicalError(
            f"Unexpected character {ch!r}", self.start_line, self.start_column
        )

    # ------------------------------------------------------------------
    # Token construction
    # ------------------------------------------------------------------
    def _make_token(
        self, token_type: TokenType, literal: Optional[Union[int, str]] = None
    ) -> Token:
        lexeme = self.source[self.start : self.current]
        return Token(
            type=token_type,
            lexeme=lexeme,
            literal=literal,
            line=self.start_line,
            column=self.start_column,
        )
