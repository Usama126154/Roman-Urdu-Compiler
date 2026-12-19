"""Phase 5 interpreter tests: happy-path execution of valid programs.

Every program here is lexically, syntactically and semantically valid, so
``run`` compiles it end to end and executes it. Output is asserted as the
**exact** stream (prompts have no newline; ``dikhao`` appends one).
"""

from roman_urdu.interpreter import ExecutionResult, interpret, run
from roman_urdu.ir import Opcode, generate
from roman_urdu.parser import parse


def out(source: str, inputs=()) -> str:
    return run(source, input_source=list(inputs)).output


def lines(source: str, inputs=()) -> list:
    return out(source, inputs).splitlines()


# ---------------------------------------------------------------------------
# Program structure
# ---------------------------------------------------------------------------
def test_empty_main_produces_empty_output():
    assert out("shuru [ ] khatam") == ""


def test_execution_result_fields():
    result = run("shuru [ dikhao(1) ] khatam")
    assert isinstance(result, ExecutionResult)
    assert result.output == "1\n"
    assert result.steps > 0
    assert result.return_type == "khali"
    assert result.return_value is None


def test_interpret_accepts_a_tac_program():
    program = generate(parse("shuru [ dikhao(2) ] khatam"))
    assert interpret(program).output == "2\n"


# ---------------------------------------------------------------------------
# Declarations and assignments
# ---------------------------------------------------------------------------
def test_declarations_and_copy_assignment():
    src = "shuru [ adad a = 1 adad b = 2 a = b dikhao(a) ] khatam"
    assert out(src) == "2\n"


def test_string_and_char_declarations():
    src = "shuru [ jumla s = \"hi\" harf c = 'A' dikhao(s) dikhao(c) ] khatam"
    assert out(src) == "hi\nA\n"


# ---------------------------------------------------------------------------
# Arithmetic
# ---------------------------------------------------------------------------
def test_arithmetic_opcodes():
    src = (
        "shuru [ adad a = 7 adad b = 2 "
        "dikhao(a + b) dikhao(a - b) dikhao(a * b) "
        "dikhao(a / b) dikhao(a % b) ] khatam"
    )
    assert out(src) == "9\n5\n14\n3\n1\n"


def test_integer_division_truncates_toward_zero():
    assert out("shuru [ dikhao(-7 / 2) ] khatam") == "-3\n"
    assert out("shuru [ dikhao(7 / -2) ] khatam") == "-3\n"
    assert out("shuru [ dikhao(-7 / -2) ] khatam") == "3\n"


def test_modulo_follows_the_dividend_sign():
    assert out("shuru [ dikhao(-7 % 2) ] khatam") == "-1\n"
    assert out("shuru [ dikhao(7 % -2) ] khatam") == "1\n"


def test_unary_negation():
    src = "shuru [ adad a = 9 dikhao(-a) dikhao(-(-a)) ] khatam"
    assert out(src) == "-9\n9\n"


# ---------------------------------------------------------------------------
# String concatenation
# ---------------------------------------------------------------------------
def test_concatenation_uses_decimal_formatting_for_integers():
    assert out('shuru [ adad n = 14 dikhao("v=" + n) ] khatam') == "v=14\n"
    assert out('shuru [ adad n = 14 dikhao(n + "!") ] khatam') == "14!\n"


def test_concatenation_of_strings_and_chars():
    src = (
        "shuru [ jumla s = \"ab\" harf c = 'c' "
        "dikhao(s + c) dikhao(c + s) ] khatam"
    )
    assert out(src) == "abc\ncab\n"


def test_chained_concatenation():
    src = (
        "kaam jumla salaam(jumla naam, adad umar) [ "
        "wapas naam + \" (\" + umar + \")\" ] "
        "shuru [ dikhao(salaam(\"Ali\", 22)) ] khatam"
    )
    assert out(src) == "Ali (22)\n"


# ---------------------------------------------------------------------------
# Comparison, logical and unary operators
# ---------------------------------------------------------------------------
def test_comparison_opcodes():
    src = (
        "shuru [ dikhao(3 == 3) dikhao(3 != 3) dikhao(2 < 3) "
        "dikhao(3 > 3) dikhao(2 <= 2) dikhao(3 >= 4) ] khatam"
    )
    assert out(src) == "1\n0\n1\n0\n1\n0\n"


def test_string_comparison_is_lexicographic():
    src = (
        "shuru [ jumla a = \"apple\" jumla b = \"banana\" "
        "dikhao(a < b) dikhao(a == b) dikhao(b > a) ] khatam"
    )
    assert out(src) == "1\n0\n1\n"


def test_logical_and_not_opcodes():
    src = (
        "shuru [ dikhao(1 aur 1) dikhao(1 aur 0) dikhao(0 ya 1) "
        "dikhao(0 ya 0) dikhao(nahi 0) dikhao(nahi 5) ] khatam"
    )
    assert out(src) == "1\n0\n1\n0\n1\n0\n"


def test_aur_and_ya_are_eager():
    src = (
        "kaam adad f() [ dikhao(\"f\") wapas 1 ] "
        "shuru [ dikhao(0 aur f()) dikhao(1 ya f()) ] khatam"
    )
    # Both calls run even though the boolean result is already determined.
    assert out(src) == "f\n0\nf\n1\n"


# ---------------------------------------------------------------------------
# Control flow
# ---------------------------------------------------------------------------
def test_if_elif_else_execution():
    src = (
        "shuru [ adad x = 5 "
        "agar (x > 10) [ dikhao(\"bara\") ] "
        "warna_agar (x == 5) [ dikhao(\"panch\") ] "
        "warna [ dikhao(\"chota\") ] ] khatam"
    )
    assert out(src) == "panch\n"


def test_if_without_else_skips_body():
    src = "shuru [ adad x = 1 agar (x > 5) [ dikhao(1) ] dikhao(2) ] khatam"
    assert out(src) == "2\n"


def test_while_loop_execution():
    src = "shuru [ adad i = 3 dohrao (i > 0) [ dikhao(i) i = i - 1 ] ] khatam"
    assert out(src) == "3\n2\n1\n"


def test_for_loop_with_declaration_initializer():
    src = "shuru [ ginti (adad i = 1; i <= 3; i = i + 1) [ dikhao(i) ] ] khatam"
    assert out(src) == "1\n2\n3\n"


def test_for_loop_with_assignment_initializer_reuses_variable():
    src = (
        "shuru [ adad i = 0 "
        "ginti (i = 5; i <= 7; i = i + 1) [ dikhao(i) ] dikhao(i) ] khatam"
    )
    assert out(src) == "5\n6\n7\n8\n"


# ---------------------------------------------------------------------------
# Functions, calls and recursion
# ---------------------------------------------------------------------------
def test_function_call_returns_value():
    src = (
        "kaam adad jama(adad a, adad b) [ wapas a + b ] "
        "shuru [ dikhao(jama(3, 4)) ] khatam"
    )
    assert out(src) == "7\n"


def test_khali_function_as_statement_call():
    src = "kaam khali salaam() [ dikhao(\"hello\") ] shuru [ salaam() ] khatam"
    assert out(src) == "hello\n"


def test_multiple_arguments_preserve_order():
    src = (
        "kaam adad farq(adad a, adad b) [ wapas a - b ] "
        "shuru [ dikhao(farq(10, 3)) ] khatam"
    )
    assert out(src) == "7\n"


def test_nested_calls_preserve_argument_order():
    src = (
        "kaam adad farq(adad a, adad b) [ wapas a - b ] "
        "shuru [ dikhao(farq(10, farq(5, 2))) dikhao(farq(farq(10, 5), 2)) ] "
        "khatam"
    )
    assert out(src) == "7\n3\n"  # 10-(5-2) and (10-5)-2


def test_recursion_uses_independent_frames():
    src = (
        "kaam adad factorial(adad n) [ "
        "agar (n <= 1) [ wapas 1 ] "
        "wapas n * factorial(n - 1) ] "
        "shuru [ dikhao(factorial(5)) ] khatam"
    )
    assert out(src) == "120\n"


def test_recursion_with_two_recursive_calls():
    src = (
        "kaam adad fib(adad n) [ "
        "agar (n < 2) [ wapas n ] "
        "wapas fib(n - 1) + fib(n - 2) ] "
        "shuru [ dikhao(fib(7)) ] khatam"
    )
    assert out(src) == "13\n"


# ---------------------------------------------------------------------------
# Shadowing
# ---------------------------------------------------------------------------
def test_variable_shadowing_at_runtime():
    src = "shuru [ adad x = 1 agar (1) [ adad x = 2 dikhao(x) ] dikhao(x) ] khatam"
    assert out(src) == "2\n1\n"


def test_deep_shadowing():
    src = (
        "shuru [ adad x = 1 agar (1) [ adad x = 2 "
        "agar (1) [ adad x = 3 dikhao(x) ] dikhao(x) ] dikhao(x) ] khatam"
    )
    assert out(src) == "3\n2\n1\n"


# ---------------------------------------------------------------------------
# Input and output
# ---------------------------------------------------------------------------
def test_input_adad_with_prompt_in_output():
    assert out('shuru [ adad n = lo("n: ") dikhao(n + 1) ] khatam', ["41"]) == "n: 42\n"


def test_input_adad_strips_whitespace():
    assert out('shuru [ adad n = lo("n: ") dikhao(n) ] khatam', ["  7  "]) == "n: 7\n"


def test_input_jumla_preserves_spaces():
    assert (
        out('shuru [ jumla s = lo("s: ") dikhao(s) ] khatam', ["  hi  "])
        == "s:   hi  \n"
    )


def test_input_harf_single_character():
    assert out("shuru [ harf c = lo(\"c: \") dikhao(c) ] khatam", ["A"]) == "c: A\n"


def test_reassignment_from_input_targets_existing_variable():
    src = 'shuru [ adad x = 0 x = lo("n: ") dikhao(x) ] khatam'
    assert out(src, ["9"]) == "n: 9\n"


# ---------------------------------------------------------------------------
# Opcode coverage
# ---------------------------------------------------------------------------
def test_opcode_set_is_the_expected_twenty_five():
    assert len(list(Opcode)) == 25


def test_every_opcode_is_generated_and_executed():
    src = (
        "kaam adad f(adad a, adad b) [ wapas a + b ] "
        "shuru [ "
        "adad n = lo(\"n: \") "
        "adad a = n - 1 "
        "adad m = n * 2 "
        "adad d = n / 2 "
        "adad r = n % 2 "
        "adad g = -n "
        "adad t = nahi n "
        "adad e1 = n == 1 "
        "adad e2 = n != 1 "
        "adad e3 = n < 1 "
        "adad e4 = n > 1 "
        "adad e5 = n <= 1 "
        "adad e6 = n >= 1 "
        "adad l1 = n aur 1 "
        "adad l2 = n ya 0 "
        "jumla s = \"v=\" + n "
        "dohrao (n > 0) [ n = n - 1 ] "
        "agar (n == 0) [ dikhao(s) ] "
        "dikhao(f(a, m)) "
        "] khatam"
    )
    program = generate(parse(src))
    used = {instr.op for instr in program.main.instructions}
    for function in program.functions.values():
        used.update(instr.op for instr in function.instructions)
    assert used == set(Opcode)

    # n = 5 -> a = 4, m = 10, loop drains n to 0, then prints "v=5" and 14.
    assert out(src, ["5"]) == "n: v=5\n14\n"
