"""Semantic analysis tests for invalid Roman Urdu programs.

Each test asserts that the analyzer reports an error (with a meaningful
message) and, where relevant, that it collects all errors instead of stopping
at the first one.
"""

from roman_urdu.errors import SemanticError
from roman_urdu.parser import parse
from roman_urdu.semantic import analyze


def errs(source: str):
    return analyze(parse(source)).errors


def one(source: str) -> SemanticError:
    found = errs(source)
    assert len(found) == 1, [str(e) for e in found]
    return found[0]


# ---------------------------------------------------------------------------
# Variables & scope
# ---------------------------------------------------------------------------
def test_duplicate_variable_in_same_scope():
    err = one("shuru [ adad x = 1 adad x = 2 ] khatam")
    assert isinstance(err, SemanticError)
    assert "already declared" in err.message


def test_undefined_variable_read():
    err = one("shuru [ dikhao(y) ] khatam")
    assert "undefined variable 'y'" in err.message


def test_assignment_to_undefined_variable():
    err = one("shuru [ x = 5 ] khatam")
    assert "undefined variable 'x'" in err.message


def test_variable_from_inner_scope_not_visible_outside():
    # 'inner' is declared inside the ``agar`` block and is out of scope after it.
    err = one("shuru [ agar (1) [ adad inner = 1 ] dikhao(inner) ] khatam")
    assert "undefined variable 'inner'" in err.message


def test_duplicate_variable_is_reported_in_loop_body_scope():
    err = one(
        "shuru [ ginti (adad i = 0; i < 3; i = i + 1) "
        "[ adad j = 1 adad j = 2 ] ] khatam"
    )
    assert "already declared" in err.message


# ---------------------------------------------------------------------------
# Declaration / assignment typing
# ---------------------------------------------------------------------------
def test_declaration_type_mismatch():
    err = one('shuru [ adad x = "s" ] khatam')
    assert "cannot initialize" in err.message


def test_assignment_type_mismatch():
    err = one('shuru [ adad x = 1 x = "s" ] khatam')
    assert "cannot assign" in err.message


# ---------------------------------------------------------------------------
# Operator typing
# ---------------------------------------------------------------------------
def test_arithmetic_requires_integer_operands():
    err = one('shuru [ jumla s = "a" jumla t = "b" dikhao(s * t) ] khatam')
    assert "requires 'adad' operands" in err.message


def test_invalid_plus_combination_is_error():
    err = one("shuru [ adad a = 1 harf c = 'x' dikhao(a + c) ] khatam")
    assert "not defined for 'adad' and 'harf'" in err.message


def test_unary_minus_requires_adad():
    err = one('shuru [ jumla s = "a" dikhao(-s) ] khatam')
    assert "requires an 'adad' operand" in err.message


def test_nahi_requires_adad():
    err = one('shuru [ jumla s = "a" dikhao(nahi s) ] khatam')
    assert "requires an 'adad' operand" in err.message


def test_comparison_requires_same_type():
    err = one('shuru [ adad a = 1 jumla s = "x" dikhao(a == s) ] khatam')
    assert "operands of the same type" in err.message


def test_condition_must_be_adad():
    err = one('shuru [ agar ("x") [ dikhao(1) ] ] khatam')
    assert "must be of type 'adad'" in err.message


def test_logical_requires_adad():
    err = one('shuru [ jumla s = "x" dikhao(1 aur s) ] khatam')
    assert "operator 'aur' requires 'adad' operands" in err.message


# ---------------------------------------------------------------------------
# lo(...) placement
# ---------------------------------------------------------------------------
def test_lo_not_allowed_as_argument():
    err = one(
        'kaam adad f(adad a) [ wapas a ] shuru [ dikhao(f(lo("x"))) ] khatam'
    )
    assert "only allowed as a declaration initializer" in err.message


def test_lo_not_allowed_as_operand():
    err = one('shuru [ adad x = lo("a") + 1 ] khatam')
    assert "only allowed as a declaration initializer" in err.message


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------
def test_undefined_function():
    err = one("shuru [ foo() ] khatam")
    assert "undefined function 'foo'" in err.message


def test_forward_function_reference_is_error():
    err = one(
        """
        kaam adad f(adad n) [ wapas g(n) ]
        kaam adad g(adad n) [ wapas n ]
        shuru [ ] khatam
        """
    )
    assert "undefined function 'g'" in err.message


def test_duplicate_function_name():
    err = one(
        """
        kaam adad f(adad n) [ wapas n ]
        kaam adad f(adad n) [ wapas n ]
        shuru [ ] khatam
        """
    )
    assert "already defined" in err.message


def test_duplicate_parameter_name():
    err = one("kaam adad f(adad a, adad a) [ wapas a ] shuru [ ] khatam")
    assert "parameter 'a' is already defined" in err.message


def test_wrong_argument_count():
    err = one(
        """
        kaam adad jama(adad a, adad b) [ wapas a + b ]
        shuru [ dikhao(jama(1)) ] khatam
        """
    )
    assert "expects 2 argument(s), got 1" in err.message


def test_wrong_argument_type():
    err = one(
        """
        kaam adad jama(adad a) [ wapas a ]
        shuru [ dikhao(jama("s")) ] khatam
        """
    )
    assert "must be of type 'adad', got 'jumla'" in err.message


def test_khali_call_cannot_be_used_as_value():
    err = one(
        """
        kaam khali salaam() [ dikhao(1) ]
        shuru [ adad x = salaam() ] khatam
        """
    )
    assert "cannot be used as a value" in err.message


def test_khali_function_cannot_return_value():
    err = one("kaam khali f() [ wapas 1 ] shuru [ ] khatam")
    assert "cannot return a value" in err.message


def test_non_khali_function_must_return_value():
    err = one("kaam adad f() [ wapas ] shuru [ ] khatam")
    assert "must return a value" in err.message


def test_return_type_mismatch():
    err = one('kaam adad f() [ wapas "s" ] shuru [ ] khatam')
    assert "cannot return a value of type 'jumla'" in err.message


# ---------------------------------------------------------------------------
# Return-path analysis
# ---------------------------------------------------------------------------
def test_missing_return_path_without_else():
    err = one(
        """
        kaam adad f(adad n) [
            agar (n > 0) [ wapas 1 ]
        ]
        shuru [ ] khatam
        """
    )
    assert "on all paths" in err.message


def test_loop_body_return_does_not_guarantee_return():
    err = one(
        """
        kaam adad f(adad n) [
            dohrao (n > 0) [ wapas 1 ]
        ]
        shuru [ ] khatam
        """
    )
    assert "on all paths" in err.message


def test_wapas_in_main_is_error():
    err = one("shuru [ wapas 1 ] khatam")
    assert "only allowed inside a function" in err.message


# ---------------------------------------------------------------------------
# ginti loop scope
# ---------------------------------------------------------------------------
def test_ginti_loop_variable_not_visible_after_loop():
    err = one(
        "shuru [ ginti (adad i = 0; i < 3; i = i + 1) [ ] dikhao(i) ] khatam"
    )
    assert "undefined variable 'i'" in err.message


def test_ginti_assignment_initializer_requires_existing_variable():
    # 'k' is used in the initializer, condition and update; each use is an
    # undefined reference and is reported.
    found = errs("shuru [ ginti (k = 0; k < 3; k = k + 1) [ ] ] khatam")
    assert found
    assert all("undefined variable 'k'" in e.message for e in found)


# ---------------------------------------------------------------------------
# Multiple errors & positions
# ---------------------------------------------------------------------------
def test_collects_multiple_errors():
    found = errs(
        """
        shuru [
            adad x = "s"
            dikhao(y)
            x = "z"
        ] khatam
        """
    )
    assert len(found) == 3, [str(e) for e in found]


def test_no_cascading_errors_for_single_bad_expression():
    # One undefined variable in an expression must yield exactly one error.
    found = errs("shuru [ adad x = 1 dikhao(y + x) ] khatam")
    assert len(found) == 1
    assert "undefined variable 'y'" in found[0].message


def test_error_kind_and_position():
    # Column counts every character: ``dikhao(zz)`` starts in column 1, so
    # the undefined identifier ``zz`` is at column 8.
    err = one("shuru [\nadad x = 1\ndikhao(zz)\n] khatam")
    assert err.kind == "SemanticError"
    assert err.line == 3
    assert err.column == 8


def test_missing_return_path_reported_at_function_position():
    found = errs(
        "kaam adad f(adad n) [\nagar (n > 0) [ wapas 1 ]\n]\nshuru [ ] khatam"
    )
    assert len(found) == 1
    assert found[0].line == 1
    assert found[0].column == 1
