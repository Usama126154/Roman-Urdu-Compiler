"""Semantic analysis tests for valid Roman Urdu programs.

Every program here must produce **no** semantic errors, and the analyzer must
build the expected function table.
"""

from roman_urdu.parser import parse
from roman_urdu.semantic import analyze


def ok(source: str):
    result = analyze(parse(source))
    assert result.errors == [], [str(e) for e in result.errors]
    assert result.ok
    return result


# ---------------------------------------------------------------------------
# Basics
# ---------------------------------------------------------------------------
def test_empty_main_program():
    ok("shuru [ ] khatam")


def test_declaration_assignment_and_output():
    ok(
        """
        shuru [
            adad x = 5
            jumla naam = "Ali"
            harf c = 'A'
            x = x + 1
            dikhao(x)
            dikhao(naam)
            dikhao(c)
        ] khatam
        """
    )


# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------
def test_integer_arithmetic():
    ok(
        """
        shuru [
            adad a = 10
            adad b = 3
            dikhao(a + b)
            dikhao(a - b)
            dikhao(a * b)
            dikhao(a / b)
            dikhao(a % b)
        ] khatam
        """
    )


def test_string_concatenation_all_allowed_combinations():
    ok(
        """
        shuru [
            jumla naam = "Ali"
            adad umar = 20
            harf grade = 'A'
            dikhao(naam + " khan")
            dikhao(naam + umar)
            dikhao(umar + naam)
            dikhao(naam + grade)
            dikhao(grade + naam)
        ] khatam
        """
    )


def test_same_type_comparisons_for_all_value_types():
    ok(
        """
        shuru [
            adad a = 1
            adad b = 2
            jumla s = "x"
            jumla t = "y"
            harf c = 'a'
            harf d = 'b'
            dikhao(a == b)
            dikhao(a != b)
            dikhao(a < b)
            dikhao(a <= b)
            dikhao(a > b)
            dikhao(a >= b)
            dikhao(s == t)
            dikhao(s != t)
            dikhao(c == d)
            dikhao(c < d)
        ] khatam
        """
    )


def test_logical_operators_and_unary():
    ok(
        """
        shuru [
            adad a = 1
            adad b = 0
            dikhao(a aur b)
            dikhao(a ya b)
            dikhao(nahi a)
            adad c = -a
            agar (a > 0 aur nahi b) [ dikhao(1) ]
        ] khatam
        """
    )


# ---------------------------------------------------------------------------
# lo(...) input typing
# ---------------------------------------------------------------------------
def test_lo_in_declarations_of_every_type():
    ok(
        """
        shuru [
            adad umar = lo("Apni umar likhein: ")
            jumla naam = lo("Naam: ")
            harf grade = lo("Grade: ")
            dikhao(umar)
            dikhao(naam)
            dikhao(grade)
        ] khatam
        """
    )


def test_lo_as_direct_assignment_value():
    ok(
        """
        shuru [
            adad x = 0
            jumla s = ""
            x = lo("number: ")
            s = lo("text: ")
            dikhao(x)
            dikhao(s)
        ] khatam
        """
    )


# ---------------------------------------------------------------------------
# Control flow
# ---------------------------------------------------------------------------
def test_if_elif_else():
    ok(
        """
        shuru [
            adad n = 5
            agar (n > 0) [
                dikhao("positive")
            ] warna_agar (n == 0) [
                dikhao("zero")
            ] warna [
                dikhao("negative")
            ]
        ] khatam
        """
    )


def test_while_loop():
    ok(
        """
        shuru [
            adad i = 3
            dohrao (i > 0) [
                dikhao(i)
                i = i - 1
            ]
        ] khatam
        """
    )


def test_for_loop_with_declaration_initializer():
    ok(
        """
        shuru [
            adad total = 0
            ginti (adad i = 0; i < 5; i = i + 1) [
                total = total + i
            ]
            dikhao(total)
        ] khatam
        """
    )


def test_for_loop_with_assignment_initializer_using_outer_variable():
    ok(
        """
        shuru [
            adad j = 0
            adad total = 0
            ginti (j = 0; j < 3; j = j + 1) [
                total = total + j
            ]
            dikhao(total)
        ] khatam
        """
    )


def test_nested_block_shadowing_is_allowed():
    ok(
        """
        shuru [
            adad x = 1
            agar (x > 0) [
                adad x = 2
                dikhao(x)
            ]
            dikhao(x)
        ] khatam
        """
    )


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------
def test_function_definition_and_call():
    result = ok(
        """
        kaam adad jama(adad a, adad b) [
            wapas a + b
        ]

        shuru [
            adad s = jama(3, 4)
            dikhao(s)
        ] khatam
        """
    )
    assert "jama" in result.functions
    assert result.functions["jama"].arity == 2


def test_khali_function_used_as_statement():
    ok(
        """
        kaam khali salaam(jumla naam) [
            dikhao(naam)
        ]

        shuru [
            salaam("Salam")
        ] khatam
        """
    )


def test_non_khali_function_used_as_statement_discards_value():
    ok(
        """
        kaam adad f() [
            wapas 1
        ]

        shuru [
            f()
        ] khatam
        """
    )


def test_self_recursion_is_allowed():
    ok(
        """
        kaam adad factorial(adad n) [
            agar (n <= 1) [
                wapas 1
            ] warna [
                wapas n * factorial(n - 1)
            ]
        ]

        shuru [
            dikhao(factorial(5))
        ] khatam
        """
    )


def test_calling_earlier_function_is_allowed():
    ok(
        """
        kaam adad double(adad n) [ wapas n * 2 ]
        kaam adad quadruple(adad n) [ wapas double(double(n)) ]

        shuru [
            dikhao(quadruple(3))
        ] khatam
        """
    )


def test_main_can_call_any_defined_function():
    ok(
        """
        kaam adad een(adad n) [ wapas n + 1 ]
        kaam adad do(adad n) [ wapas n + 2 ]

        shuru [
            dikhao(een(1))
            dikhao(do(1))
        ] khatam
        """
    )


def test_return_on_all_paths_via_if_else():
    ok(
        """
        kaam adad sign(adad n) [
            agar (n > 0) [
                wapas 1
            ] warna [
                wapas 0
            ]
        ]

        shuru [
            dikhao(sign(7))
        ] khatam
        """
    )


def test_return_on_all_paths_with_elif_chain():
    ok(
        """
        kaam jumla label(adad n) [
            agar (n > 0) [
                wapas "pos"
            ] warna_agar (n == 0) [
                wapas "zero"
            ] warna [
                wapas "neg"
            ]
        ]

        shuru [
            dikhao(label(2))
        ] khatam
        """
    )


def test_ginti_loop_scope_does_not_leak_but_body_sees_loop_variable():
    # The loop variable is visible *inside* the loop (including the body).
    ok(
        """
        shuru [
            adad total = 0
            ginti (adad i = 0; i < 3; i = i + 1) [
                total = total + i
            ]
            dikhao(total)
        ] khatam
        """
    )
