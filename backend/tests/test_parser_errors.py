"""Unit tests for syntax-error reporting in the parser."""

import pytest

from roman_urdu.errors import ParseError
from roman_urdu.parser import parse


def fail(source: str) -> ParseError:
    with pytest.raises(ParseError) as excinfo:
        parse(source)
    return excinfo.value


# ---------------------------------------------------------------------------
# Program structure errors
# ---------------------------------------------------------------------------
def test_empty_source():
    fail("")


def test_missing_shuru():
    err = fail("adad x = 5")
    assert "shuru" in err.message


def test_missing_khatam():
    fail("shuru [ ]")


def test_trailing_code_after_khatam():
    err = fail("shuru [ ] khatam adad")
    assert "khatam" in err.message


def test_function_after_shuru():
    fail("shuru [ kaam adad f ( ) [ ] ] khatam")


# ---------------------------------------------------------------------------
# Statement errors
# ---------------------------------------------------------------------------
def test_missing_closing_bracket():
    fail("shuru [ dikhao ( 1 ) khatam")


def test_identifier_without_assignment_or_call():
    err = fail("shuru [ x + 1 ] khatam")
    assert "identifier 'x'" in err.message


def test_khali_is_not_a_variable_type():
    err = fail("shuru [ khali x = 5 ] khatam")
    assert "type" in err.message


def test_missing_paren_after_dikhao():
    fail("shuru [ dikhao 5 ] khatam")


def test_stray_warna():
    fail("shuru [ warna [ ] ] khatam")


def test_error_has_position_attributes():
    err = fail("shuru [ , ] khatam")
    assert err.line == 1
    assert err.column == 9


# ---------------------------------------------------------------------------
# Input / function errors
# ---------------------------------------------------------------------------
def test_lo_requires_string_prompt():
    fail('shuru [ adad x = lo ( 5 ) ] khatam')


def test_function_parameter_cannot_be_khali():
    fail("kaam adad f ( khali a ) [ ] shuru [ ] khatam")


def test_function_return_type_must_be_valid():
    fail("kaam unknown f ( ) [ ] shuru [ ] khatam")


# ---------------------------------------------------------------------------
# For-loop header errors
# ---------------------------------------------------------------------------
def test_for_missing_semicolon():
    err = fail("shuru [ ginti ( adad i = 0 i < 5 ; i = i + 1 ) [ ] ] khatam")
    assert ";" in err.message


def test_for_update_must_be_assignment():
    fail("shuru [ ginti ( adad i = 0; i < 5; dikhao(i) ) [ ] ] khatam")


# ---------------------------------------------------------------------------
# Documented 'wapas' grammar limitation
# ---------------------------------------------------------------------------
def test_identifier_after_wapas_then_equals_is_an_error():
    # 'wapas x' greedily consumes 'x' as the return value, so the left-over
    # '=' is not a valid statement start.
    err = fail("kaam khali f ( ) [ wapas x = 5 ] shuru [ ] khatam")
    assert "=" in err.message
