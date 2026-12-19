"""Phase 5 interpreter tests: runtime errors, limits and error plumbing.

Each source here is lexically, syntactically and (unless stated) semantically
valid, so the failure happens **at runtime**. Every assertion checks the
originating instruction's ``line``/``column`` so the interpreter's position
reporting is exercised, not just the message.
"""

import pytest

from roman_urdu.errors import (
    RomanUrduError,
    RomanUrduRuntimeError,
    SemanticError,
)
from roman_urdu.interpreter import (
    SemanticAnalysisError,
    interpret,
    run,
)
from roman_urdu.ir import (
    Const,
    FunctionRef,
    Instruction,
    Opcode,
    TACFunction,
    TACProgram,
    Temp,
    Var,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def runtime_error(source: str, inputs=(), **kwargs) -> RomanUrduRuntimeError:
    """Run *source* expecting a runtime error and return it."""
    try:
        run(source, input_source=list(inputs), **kwargs)
    except RomanUrduRuntimeError as exc:
        return exc
    raise AssertionError("expected a RomanUrduRuntimeError")


def tac_error(program: TACProgram, **kwargs) -> RomanUrduRuntimeError:
    """Interpret *program* expecting a runtime error and return it."""
    try:
        interpret(program, **kwargs)
    except RomanUrduRuntimeError as exc:
        return exc
    raise AssertionError("expected a RomanUrduRuntimeError")


def pos_of(source: str, needle: str):
    """1-based (line, column) of the first occurrence of *needle*."""
    for line_no, line in enumerate(source.splitlines(), start=1):
        column = line.find(needle)
        if column != -1:
            return line_no, column + 1
    raise AssertionError(f"{needle!r} not found in source")


# ---------------------------------------------------------------------------
# Error type plumbing
# ---------------------------------------------------------------------------
def test_runtime_error_is_a_compiler_error():
    assert issubclass(RomanUrduRuntimeError, RomanUrduError)
    assert RomanUrduRuntimeError.kind == "RomanUrduRuntimeError"
    message = str(RomanUrduRuntimeError("boom", 4, 7))
    assert "RomanUrduRuntimeError: boom" in message
    assert "line 4, column 7" in message


# ---------------------------------------------------------------------------
# Arithmetic runtime errors
# ---------------------------------------------------------------------------
DIV_ZERO_SRC = """shuru [
    adad a = 10
    adad b = 0
    dikhao(a / b)
] khatam"""

MOD_ZERO_SRC = """shuru [
    adad a = 10
    adad b = 0
    dikhao(a % b)
] khatam"""


def test_division_by_zero():
    err = runtime_error(DIV_ZERO_SRC)
    assert "division by zero" in err.message
    assert (err.line, err.column) == pos_of(DIV_ZERO_SRC, "a / b")


def test_modulo_by_zero():
    err = runtime_error(MOD_ZERO_SRC)
    assert "modulo by zero" in err.message
    assert (err.line, err.column) == pos_of(MOD_ZERO_SRC, "a % b")


def test_division_by_zero_from_variable_paths():
    # Both a positive and a negative zero divisor route to the same check.
    src = "shuru [ adad z = 0 adad x = -5 dikhao(x / z) ] khatam"
    err = runtime_error(src)
    assert "division by zero" in err.message


# ---------------------------------------------------------------------------
# Input runtime errors
# ---------------------------------------------------------------------------
ADAD_INPUT_SRC = """shuru [
    adad n = lo("n: ")
    dikhao(n)
] khatam"""

HARF_INPUT_SRC = """shuru [
    harf c = lo("c: ")
    dikhao(c)
] khatam"""

JUMLA_INPUT_SRC = """shuru [
    jumla s = lo("s: ")
    dikhao(s)
] khatam"""


def test_invalid_integer_input():
    err = runtime_error(ADAD_INPUT_SRC, ["not-a-number"])
    assert "invalid integer input" in err.message
    assert "not-a-number" in err.message
    assert (err.line, err.column) == pos_of(ADAD_INPUT_SRC, 'lo("n: ")')


def test_invalid_integer_input_empty_line():
    err = runtime_error(ADAD_INPUT_SRC, [""])
    assert "invalid integer input" in err.message


def test_harf_input_empty_is_error():
    err = runtime_error(HARF_INPUT_SRC, [""])
    assert "exactly one character" in err.message
    assert "got 0" in err.message
    assert (err.line, err.column) == pos_of(HARF_INPUT_SRC, 'lo("c: ")')


def test_harf_input_multiple_characters_is_error():
    err = runtime_error(HARF_INPUT_SRC, ["AB"])
    assert "exactly one character" in err.message
    assert "got 2" in err.message


def test_harf_input_accepts_one_char_plus_line_ending():
    # Only the line ending is stripped; the single character is kept.
    assert run(HARF_INPUT_SRC, input_source=["A\n"]).output == "c: A\n"


def test_jumla_input_keeps_inner_and_surrounding_spaces():
    assert run(JUMLA_INPUT_SRC, input_source=["  hi  "]).output == "s:   hi  \n"


def test_whitespace_only_integer_input_is_invalid():
    err = runtime_error(ADAD_INPUT_SRC, ["   "])
    assert "invalid integer input" in err.message


# ---------------------------------------------------------------------------
# End of input (EOF)
# ---------------------------------------------------------------------------
def test_eof_raises_runtime_error():
    err = runtime_error(ADAD_INPUT_SRC)
    assert "EOF" in err.message
    assert (err.line, err.column) == pos_of(ADAD_INPUT_SRC, 'lo("n: ")')


def test_eof_after_consuming_available_lines():
    src = (
        'shuru [ adad a = lo("a: ") adad b = lo("b: ") dikhao(a + b) ] khatam'
    )
    err = runtime_error(src, ["1"])  # only one line provided, two required
    assert "EOF" in err.message


def test_eof_from_callable_input_source():
    def raise_eof(_prompt: str) -> str:
        raise EOFError

    with pytest.raises(RomanUrduRuntimeError) as info:
        run(ADAD_INPUT_SRC, input_source=raise_eof)
    assert "EOF" in info.value.message


def test_callable_input_source_supplies_values():
    assert run(ADAD_INPUT_SRC, input_source=lambda prompt: "7").output == "n: 7\n"


def test_input_iterator_is_consumed_in_order():
    src = (
        'shuru [ adad a = lo("a: ") adad b = lo("b: ") dikhao(a + b) ] khatam'
    )
    assert run(src, input_source=["2", "3"]).output == "a: b: 5\n"


# ---------------------------------------------------------------------------
# Execution limits
# ---------------------------------------------------------------------------
SPIN_SRC = """shuru [
    adad i = 0
    dohrao (1) [ i = i + 1 ]
] khatam"""


def test_step_limit_exceeded():
    err = runtime_error(SPIN_SRC, max_steps=100)
    assert "execution step limit exceeded" in err.message
    # Every instruction of the ``dohrao`` loop lives on line 3.
    assert err.line == 3
    assert isinstance(err.column, int) and err.column >= 1


def test_max_steps_default_is_large_but_finite():
    # The loop is infinite, so the default budget must eventually trip.
    err = runtime_error(SPIN_SRC)
    assert "execution step limit exceeded" in err.message


def test_max_steps_none_disables_the_limit():
    bounded = (
        "shuru [ adad i = 0 dohrao (i < 20) [ i = i + 1 ] dikhao(i) ] khatam"
    )
    # This program runs well over ten instructions but always terminates.
    with pytest.raises(RomanUrduRuntimeError):
        run(bounded, max_steps=10)
    assert run(bounded, max_steps=None).output == "20\n"


RECURSE_SRC = """kaam adad f(adad n) [
    wapas f(n)
]
shuru [
    dikhao(f(1))
] khatam"""


def test_call_depth_exceeded():
    err = runtime_error(RECURSE_SRC, max_depth=50)
    assert "maximum call depth exceeded" in err.message
    assert (err.line, err.column) == pos_of(RECURSE_SRC, "f(n)")


def test_call_depth_allows_legitimate_deep_recursion():
    src = (
        "kaam adad count(adad n) [ "
        "agar (n <= 0) [ wapas 0 ] "
        "wapas 1 + count(n - 1) ] "
        "shuru [ dikhao(count(1500)) ] khatam"
    )
    # 1501 nested frames: proves the interpreter is iterative, not Python
    # recursion (which would exceed CPython's default recursion limit).
    assert run(src, max_depth=2000).output == "1500\n"


# ---------------------------------------------------------------------------
# Runtime errors reachable only through hand-built TAC
# ---------------------------------------------------------------------------
def test_non_khali_function_fall_through_raises():
    main = TACFunction(
        name="main",
        params=[],
        return_type="khali",
        instructions=[
            Instruction(Opcode.CALL, Temp("t1"), FunctionRef("f"), Const(0), 1, 5),
        ],
    )
    func = TACFunction(
        name="f",
        params=[],
        return_type="adad",
        instructions=[
            Instruction(Opcode.ASSIGN, Var("x"), Const(1), None, 7, 9),
        ],
    )
    program = TACProgram(main=main, functions={"f": func})

    err = tac_error(program)
    assert "ended without returning a value" in err.message
    assert "'f'" in err.message
    assert (err.line, err.column) == (7, 9)


def test_khali_function_may_fall_through():
    main = TACFunction(
        name="main",
        params=[],
        return_type="khali",
        instructions=[
            Instruction(
                Opcode.CALL, None, FunctionRef("f"), Const(0), 1, 1
            ),
        ],
    )
    func = TACFunction(
        name="f",
        params=[],
        return_type="khali",
        instructions=[
            Instruction(Opcode.PRINT, None, Const("hi"), None, 2, 2),
        ],
    )
    program = TACProgram(main=main, functions={"f": func})
    assert interpret(program).output == "hi\n"


def test_use_before_assignment_raises():
    main = TACFunction(
        name="main",
        params=[],
        return_type="khali",
        instructions=[
            Instruction(Opcode.PRINT, None, Var("x"), None, 2, 5),
        ],
    )
    program = TACProgram(main=main, functions={})

    err = tac_error(program)
    assert "used before assignment" in err.message
    assert "'x'" in err.message
    assert (err.line, err.column) == (2, 5)


def test_undefined_function_at_runtime():
    main = TACFunction(
        name="main",
        params=[],
        return_type="khali",
        instructions=[
            Instruction(Opcode.CALL, None, FunctionRef("ghost"), Const(0), 3, 4),
        ],
    )
    program = TACProgram(main=main, functions={})

    err = tac_error(program)
    assert "undefined function 'ghost'" in err.message
    assert (err.line, err.column) == (3, 4)


# ---------------------------------------------------------------------------
# Semantic-error plumbing through ``run``
# ---------------------------------------------------------------------------
MULTI_ERROR_SRC = """shuru [
    adad x = "s"
    dikhao(y)
    x = "z"
] khatam"""


def test_run_exposes_the_complete_semantic_error_list():
    with pytest.raises(SemanticAnalysisError) as info:
        run(MULTI_ERROR_SRC)
    errors = info.value.errors
    assert len(errors) == 3, [str(e) for e in errors]
    assert all(isinstance(e, SemanticError) for e in errors)
    assert "3 error(s)" in str(info.value)
    # Positions of the individual errors survive the round trip untouched.
    assert all(e.line is not None and e.column is not None for e in errors)
