"""Unit tests for lexical error handling in the Roman Urdu lexer."""

import pytest

from roman_urdu.errors import LexicalError
from roman_urdu.lexer import Lexer


def lex(source):
    return Lexer(source).tokenize()


# ---------------------------------------------------------------------------
# Unterminated constructs
# ---------------------------------------------------------------------------
def test_unterminated_string():
    with pytest.raises(LexicalError) as excinfo:
        lex('"abc')
    assert excinfo.value.line == 1
    assert excinfo.value.column == 1


def test_unterminated_string_newline_is_error():
    # String starts at column 10 on line 1; a newline terminates it.
    with pytest.raises(LexicalError) as excinfo:
        lex('adad x = "abc\n')
    assert excinfo.value.line == 1
    assert excinfo.value.column == 10


def test_unterminated_block_comment():
    with pytest.raises(LexicalError) as excinfo:
        lex("adad /* oops")
    assert excinfo.value.line == 1
    assert excinfo.value.column == 6


def test_unterminated_block_comment_multiline():
    with pytest.raises(LexicalError) as excinfo:
        lex("adad\nadad\n/* oops")
    assert excinfo.value.line == 3
    assert excinfo.value.column == 1


# ---------------------------------------------------------------------------
# Invalid characters
# ---------------------------------------------------------------------------
def test_invalid_character():
    with pytest.raises(LexicalError) as excinfo:
        lex("adad @")
    assert excinfo.value.line == 1
    assert excinfo.value.column == 6


def test_bang_alone_is_invalid():
    with pytest.raises(LexicalError):
        lex("!")


def test_error_on_later_line_reports_correct_line():
    with pytest.raises(LexicalError) as excinfo:
        lex("adad\nadad\n@")
    assert excinfo.value.line == 3
    assert excinfo.value.column == 1


# ---------------------------------------------------------------------------
# Character literal errors
# ---------------------------------------------------------------------------
def test_empty_char_literal():
    with pytest.raises(LexicalError) as excinfo:
        lex("''")
    assert excinfo.value.line == 1
    assert excinfo.value.column == 1


def test_multi_character_literal():
    with pytest.raises(LexicalError):
        lex("'ab'")


def test_unterminated_char_literal():
    with pytest.raises(LexicalError):
        lex("'a")


# ---------------------------------------------------------------------------
# Error reporting
# ---------------------------------------------------------------------------
def test_error_message_contains_position():
    with pytest.raises(LexicalError) as excinfo:
        lex("adad @")
    message = str(excinfo.value)
    assert "line 1" in message
    assert "column 6" in message


def test_lexer_stops_at_first_error():
    # The '@' error should be raised rather than returning any tokens.
    with pytest.raises(LexicalError):
        lex("adad @ agar")
