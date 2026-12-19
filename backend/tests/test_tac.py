"""Tests for the Phase 4 three-address code (TAC) generator.

Every program here is syntactically and semantically valid (the generator
assumes semantic analysis has succeeded). Tests inspect the emitted
instruction stream: opcodes, operands, labels, and source positions.
"""

import pytest

from roman_urdu.ir import (
    Const,
    FunctionRef,
    Opcode,
    TACProgram,
    Temp,
    TypeRef,
    Var,
    generate,
)
from roman_urdu.parser import parse


def tac(source: str) -> TACProgram:
    return generate(parse(source))


def mains(source: str):
    return tac(source).main.instructions


def ops(instrs):
    return [i.op for i in instrs]


# ---------------------------------------------------------------------------
# Program structure
# ---------------------------------------------------------------------------
def test_program_has_separate_main_and_functions():
    prog = tac("kaam adad f() [ wapas 1 ] shuru [ ] khatam")
    assert isinstance(prog, TACProgram)
    assert prog.main.name == "main"
    assert prog.main.return_type == "khali"
    assert prog.main.params == []
    assert set(prog.functions) == {"f"}


def test_empty_main_produces_no_instructions():
    assert mains("shuru [ ] khatam") == []


def test_empty_function_body():
    prog = tac("kaam khali f() [ ] shuru [ ] khatam")
    assert prog.functions["f"].instructions == []


# ---------------------------------------------------------------------------
# Declarations and assignments
# ---------------------------------------------------------------------------
def test_integer_declaration():
    instrs = mains("shuru [ adad x = 5 ] khatam")
    assert ops(instrs) == [Opcode.ASSIGN]
    assert instrs[0].dest == Var("x")
    assert instrs[0].arg1 == Const(5)
    assert instrs[0].arg2 is None


def test_string_and_char_declarations():
    instrs = mains("shuru [ jumla s = \"hi\" harf c = 'A' ] khatam")
    assert instrs[0].dest == Var("s") and instrs[0].arg1 == Const("hi")
    assert instrs[1].dest == Var("c") and instrs[1].arg1 == Const("A")


def test_reassignment_reuses_same_variable():
    instrs = mains("shuru [ adad x = 1 x = 2 ] khatam")
    assert ops(instrs) == [Opcode.ASSIGN, Opcode.ASSIGN]
    assert instrs[0].dest == Var("x")
    assert instrs[1].dest == Var("x")


def test_assignment_copies_variable_operand():
    instrs = mains("shuru [ adad a = 1 adad b = 2 a = b ] khatam")
    last = instrs[-1]
    assert last.op is Opcode.ASSIGN
    assert last.dest == Var("a")
    assert last.arg1 == Var("b")


# ---------------------------------------------------------------------------
# Arithmetic and string concatenation
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "symbol, opcode",
    [("-", Opcode.SUB), ("*", Opcode.MUL), ("/", Opcode.DIV), ("%", Opcode.MOD)],
)
def test_arithmetic_opcodes(symbol, opcode):
    instrs = mains(
        f"shuru [ adad a = 6 adad b = 2 dikhao(a {symbol} b) ] khatam"
    )
    assert opcode in ops(instrs)


def test_integer_addition_uses_add_not_concat():
    instrs = mains("shuru [ adad a = 1 adad b = 2 dikhao(a + b) ] khatam")
    assert Opcode.ADD in ops(instrs)
    assert Opcode.CONCAT not in ops(instrs)


@pytest.mark.parametrize("expr", ["s + t", "s + n", "n + s", "s + c", "c + s"])
def test_string_concatenation_uses_concat(expr):
    src = (
        "shuru [ jumla s = \"x\" jumla t = \"y\" adad n = 1 harf c = 'a' "
        f"dikhao({expr}) ] khatam"
    )
    instrs = mains(src)
    assert Opcode.CONCAT in ops(instrs)
    assert Opcode.ADD not in ops(instrs)


def test_concatenation_result_is_a_temp_printed():
    instrs = mains("shuru [ jumla s = \"a\" adad n = 1 dikhao(s + n) ] khatam")
    concat = next(i for i in instrs if i.op is Opcode.CONCAT)
    assert concat.dest == Temp("t1")
    assert instrs[-1].op is Opcode.PRINT
    assert instrs[-1].arg1 == Temp("t1")


# ---------------------------------------------------------------------------
# Precedence and evaluation order
# ---------------------------------------------------------------------------
def test_precedence_multiplication_before_addition():
    instrs = mains("shuru [ adad r = 2 + 3 * 4 ] khatam")
    assert ops(instrs) == [Opcode.MUL, Opcode.ADD, Opcode.ASSIGN]
    mul, add, assign = instrs
    assert mul.dest == Temp("t1")
    assert mul.arg1 == Const(3) and mul.arg2 == Const(4)
    assert add.arg1 == Const(2) and add.arg2 == Temp("t1")
    assert assign.dest == Var("r") and assign.arg1 == Temp("t2")


def test_left_associativity_of_subtraction():
    instrs = mains(
        "shuru [ adad a = 1 adad b = 2 adad c = 3 adad r = a - b - c ] khatam"
    )
    assert ops(instrs)[-3:] == [Opcode.SUB, Opcode.SUB, Opcode.ASSIGN]
    first, second, _ = instrs[-3:]
    assert first.arg1 == Var("a") and first.arg2 == Var("b")
    assert second.arg1 == Temp("t1") and second.arg2 == Var("c")


def test_operands_evaluated_left_to_right():
    src = (
        "kaam adad f() [ wapas 1 ] kaam adad g() [ wapas 2 ] "
        "shuru [ adad r = f() + g() ] khatam"
    )
    calls = [i for i in mains(src) if i.op is Opcode.CALL]
    assert [c.arg1.name for c in calls] == ["f", "g"]


# ---------------------------------------------------------------------------
# Comparison, logical and unary operators
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "symbol, opcode",
    [
        ("==", Opcode.EQ),
        ("!=", Opcode.NE),
        ("<", Opcode.LT),
        (">", Opcode.GT),
        ("<=", Opcode.LE),
        (">=", Opcode.GE),
    ],
)
def test_comparison_opcodes(symbol, opcode):
    instrs = mains(
        f"shuru [ adad a = 1 adad b = 2 adad r = a {symbol} b ] khatam"
    )
    assert opcode in ops(instrs)
    cmp_instr = next(i for i in instrs if i.op is opcode)
    assert cmp_instr.dest == Temp("t1")


def test_string_comparison_uses_comparison_opcode():
    instrs = mains(
        "shuru [ jumla a = \"x\" jumla b = \"y\" adad r = a == b ] khatam"
    )
    assert Opcode.EQ in ops(instrs)


def test_logical_opcodes():
    instrs = mains(
        "shuru [ adad a = 1 adad b = 0 adad r = a aur b adad s = a ya b ] khatam"
    )
    assert Opcode.AND in ops(instrs)
    assert Opcode.OR in ops(instrs)


def test_unary_neg_and_not():
    instrs = mains("shuru [ adad a = 1 adad r = -a adad s = nahi a ] khatam")
    assert Opcode.NEG in ops(instrs)
    assert Opcode.NOT in ops(instrs)


def test_eager_aur_evaluates_both_operands():
    src = "kaam adad f() [ wapas 1 ] shuru [ adad r = f() aur f() ] khatam"
    instrs = mains(src)
    assert ops(instrs).count(Opcode.CALL) == 2
    assert Opcode.AND in ops(instrs)


def test_eager_ya_evaluates_both_operands():
    src = "kaam adad f() [ wapas 1 ] shuru [ adad r = f() ya f() ] khatam"
    instrs = mains(src)
    assert ops(instrs).count(Opcode.CALL) == 2
    assert Opcode.OR in ops(instrs)


# ---------------------------------------------------------------------------
# Control flow
# ---------------------------------------------------------------------------
def test_if_else_labels_and_jumps():
    instrs = mains(
        "shuru [ adad x = 5 agar (x > 0) [ dikhao(1) ] warna [ dikhao(0) ] ] khatam"
    )
    o = ops(instrs)
    assert Opcode.IF_FALSE in o and Opcode.GOTO in o
    assert o.count(Opcode.LABEL) == 2

    goto = next(i for i in instrs if i.op is Opcode.GOTO)
    last_label = [i for i in instrs if i.op is Opcode.LABEL][-1]
    assert goto.arg1 == last_label.arg1  # GOTO jumps to the end

    iff = next(i for i in instrs if i.op is Opcode.IF_FALSE)
    first_label = [i for i in instrs if i.op is Opcode.LABEL][0]
    assert iff.arg2 == first_label.arg1  # false jumps to the else clause


def test_if_without_else():
    instrs = mains("shuru [ adad x = 1 agar (x > 0) [ dikhao(1) ] ] khatam")
    o = ops(instrs)
    assert Opcode.IF_FALSE in o and Opcode.GOTO in o
    assert o.count(Opcode.LABEL) == 2


def test_elif_chain_structure():
    src = (
        "shuru [ adad n = 5 agar (n > 0) [ dikhao(1) ] "
        "warna_agar (n == 0) [ dikhao(2) ] warna [ dikhao(3) ] ] khatam"
    )
    o = ops(mains(src))
    assert o.count(Opcode.IF_FALSE) == 2
    assert o.count(Opcode.GOTO) == 2
    assert o.count(Opcode.LABEL) == 3


def test_while_loop_structure():
    instrs = mains("shuru [ adad i = 3 dohrao (i > 0) [ i = i - 1 ] ] khatam")
    assert ops(instrs).count(Opcode.LABEL) == 2
    start = next(i for i in instrs if i.op is Opcode.LABEL).arg1
    goto = next(i for i in instrs if i.op is Opcode.GOTO)
    assert goto.arg1 == start
    iff = next(i for i in instrs if i.op is Opcode.IF_FALSE)
    end = [i for i in instrs if i.op is Opcode.LABEL][-1].arg1
    assert iff.arg2 == end


def test_for_loop_structure():
    src = (
        "shuru [ adad total = 0 "
        "ginti (adad i = 0; i < 3; i = i + 1) [ total = total + i ] ] khatam"
    )
    o = ops(mains(src))
    assert o == [
        Opcode.ASSIGN,   # total = 0
        Opcode.ASSIGN,   # i = 0 (loop initializer)
        Opcode.LABEL,    # loop head
        Opcode.LT,       # i < 3
        Opcode.IF_FALSE,  # exit test
        Opcode.ADD,      # total + i
        Opcode.ASSIGN,   # total = ...
        Opcode.ADD,      # i + 1
        Opcode.ASSIGN,   # i = ...
        Opcode.GOTO,     # back edge
        Opcode.LABEL,    # loop end
    ]


# ---------------------------------------------------------------------------
# Functions, parameters and calls
# ---------------------------------------------------------------------------
def test_function_definition_and_return():
    prog = tac("kaam adad jama(adad a, adad b) [ wapas a + b ] shuru [ ] khatam")
    fn = prog.functions["jama"]
    assert fn.return_type == "adad"
    assert [p.name for p in fn.params] == ["a", "b"]
    assert ops(fn.instructions) == [Opcode.ADD, Opcode.RETURN]
    assert fn.instructions[-1].arg1 == Temp("t1")


def test_call_uses_functionref_not_const():
    instrs = mains("kaam adad f(adad a) [ wapas a ] shuru [ dikhao(f(1)) ] khatam")
    call = next(i for i in instrs if i.op is Opcode.CALL)
    assert isinstance(call.arg1, FunctionRef)
    assert not isinstance(call.arg1, Const)
    assert call.arg1.name == "f"
    assert call.arg2 == Const(1)  # argument count


def test_params_precede_call_in_order():
    src = (
        "kaam adad jama(adad a, adad b) [ wapas a + b ] "
        "shuru [ dikhao(jama(1, 2)) ] khatam"
    )
    instrs = mains(src)
    assert ops(instrs)[:3] == [Opcode.PARAM, Opcode.PARAM, Opcode.CALL]
    assert instrs[0].arg1 == Const(1)
    assert instrs[1].arg1 == Const(2)
    # Counters are global (decision 6): jama's own ``a + b`` already consumed
    # t1, so main's call result is the next temporary, t2.
    assert instrs[2].dest == Temp("t2")
    assert instrs[2].arg2 == Const(2)


def test_nested_function_calls():
    src = (
        "kaam adad jama(adad a, adad b) [ wapas a + b ] "
        "shuru [ adad r = jama(jama(1, 2), 3) ] khatam"
    )
    instrs = mains(src)
    assert ops(instrs) == [
        Opcode.PARAM,
        Opcode.PARAM,
        Opcode.CALL,
        Opcode.PARAM,
        Opcode.PARAM,
        Opcode.CALL,
        Opcode.ASSIGN,
    ]
    calls = [i for i in instrs if i.op is Opcode.CALL]
    # Counters are global (decision 6): jama's ``a + b`` used t1, so the inner
    # call is t2 and the outer call is t3.
    assert calls[0].dest == Temp("t2")
    assert calls[1].dest == Temp("t3")
    assert calls[1].arg1 == FunctionRef("jama")


def test_khali_call_statement_has_no_dest():
    instrs = mains("kaam khali p() [ dikhao(1) ] shuru [ p() ] khatam")
    call = next(i for i in instrs if i.op is Opcode.CALL)
    assert call.dest is None
    assert call.arg1 == FunctionRef("p")
    assert call.arg2 == Const(0)


def test_non_khali_call_as_statement_has_no_dest():
    instrs = mains("kaam adad f() [ wapas 1 ] shuru [ f() ] khatam")
    call = next(i for i in instrs if i.op is Opcode.CALL)
    assert call.dest is None


# ---------------------------------------------------------------------------
# Input and output
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "type_name, prompt",
    [("adad", "n: "), ("jumla", "s: "), ("harf", "c: ")],
)
def test_input_uses_typeref(type_name, prompt):
    instrs = mains(f'shuru [ {type_name} v = lo("{prompt}") ] khatam')
    instr = instrs[0]
    assert instr.op is Opcode.INPUT
    assert instr.dest == Var("v")
    assert instr.arg1 == Const(prompt)
    assert isinstance(instr.arg2, TypeRef)
    assert not isinstance(instr.arg2, Const)
    assert instr.arg2.name == type_name


def test_lo_as_assignment_value_targets_existing_variable():
    instrs = mains('shuru [ adad x = 0 x = lo("n: ") ] khatam')
    assert instrs[-1].op is Opcode.INPUT
    assert instrs[-1].dest == Var("x")
    assert instrs[-1].arg2 == TypeRef("adad")


def test_output_statement():
    instrs = mains("shuru [ adad x = 1 dikhao(x) ] khatam")
    assert instrs[-1].op is Opcode.PRINT
    assert instrs[-1].arg1 == Var("x")


# ---------------------------------------------------------------------------
# Scope consistency with the semantic analyzer
# ---------------------------------------------------------------------------
def test_shadowing_assigns_unique_names():
    src = (
        "shuru [ adad x = 1 agar (1) [ adad x = 2 dikhao(x) ] dikhao(x) ] khatam"
    )
    prints = [i for i in mains(src) if i.op is Opcode.PRINT]
    assert prints[0].arg1 == Var("x_2")  # inner shadow
    assert prints[1].arg1 == Var("x")    # outer variable


def test_every_declaration_is_unique():
    src = (
        "shuru [ adad x = 1 agar (1) [ adad x = 2 ] "
        "agar (1) [ adad x = 3 ] ] khatam"
    )
    dests = [i.dest.name for i in mains(src) if i.op is Opcode.ASSIGN]
    assert dests == ["x", "x_2", "x_3"]


def test_variable_not_visible_after_block():
    # The generator mirrors the semantic analyzer: an inner-block variable is
    # unresolvable after the block closes.
    with pytest.raises(TypeError):
        generate(parse("shuru [ agar (1) [ adad y = 5 ] dikhao(y) ] khatam"))


def test_function_param_shadowable_in_body():
    prog = tac("kaam adad f(adad a) [ adad a = 2 wapas a ] shuru [ ] khatam")
    fn = prog.functions["f"]
    assert fn.params == [Var("a")]
    assigned = [i for i in fn.instructions if i.op is Opcode.ASSIGN][0]
    assert assigned.dest == Var("a_2")
    assert fn.instructions[-1].arg1 == Var("a_2")


def test_ginti_declaration_initializer_creates_loop_variable():
    instrs = mains("shuru [ ginti (adad i = 0; i < 3; i = i + 1) [ ] ] khatam")
    assert ops(instrs) == [
        Opcode.ASSIGN,
        Opcode.LABEL,
        Opcode.LT,
        Opcode.IF_FALSE,
        Opcode.ADD,
        Opcode.ASSIGN,
        Opcode.GOTO,
        Opcode.LABEL,
    ]
    assert instrs[0].dest == Var("i")
    assert instrs[2].arg1 == Var("i")


def test_ginti_assignment_initializer_uses_existing_variable():
    src = "shuru [ adad j = 0 ginti (j = 0; j < 3; j = j + 1) [ ] ] khatam"
    instrs = mains(src)
    # Only variables (not the condition/update temporaries) are of interest.
    var_names = {i.dest.name for i in instrs if isinstance(i.dest, Var)}
    assert var_names == {"j"}  # no shadowing: the loop reuses the outer variable


def test_loop_variable_visible_inside_and_outer_after_loop():
    src = (
        "shuru [ adad i = 9 ginti (adad i = 0; i < 3; i = i + 1) "
        "[ dikhao(i) ] dikhao(i) ] khatam"
    )
    prints = [i for i in mains(src) if i.op is Opcode.PRINT]
    assert prints[0].arg1 == Var("i_2")  # loop variable inside the loop
    assert prints[1].arg1 == Var("i")    # outer variable after the loop


def test_loop_variable_not_visible_after_loop():
    with pytest.raises(TypeError):
        generate(
            parse(
                "shuru [ ginti (adad i = 0; i < 3; i = i + 1) [ ] dikhao(i) ] khatam"
            )
        )


# ---------------------------------------------------------------------------
# Counters and positions
# ---------------------------------------------------------------------------
def test_temporaries_are_monotonic_and_unique():
    instrs = mains("shuru [ adad a = 2 + 3 * 4 - 1 ] khatam")
    temps = [i.dest.name for i in instrs if isinstance(i.dest, Temp)]
    assert temps == [f"t{k}" for k in range(1, len(temps) + 1)]


def test_labels_are_uniquely_numbered():
    src = "shuru [ adad a = 1 agar (a) [ agar (a) [ ] ] dohrao (a) [ ] ] khatam"
    numbers = sorted(
        int(i.arg1.name[1:]) for i in mains(src) if i.op is Opcode.LABEL
    )
    assert numbers == list(range(1, len(numbers) + 1))


def test_source_positions_preserved():
    instrs = mains("shuru [\nadad x = 5\ndikhao(x)\n] khatam")
    assert instrs[0].line == 2
    assert instrs[1].line == 3


def test_declaration_column_is_type_position():
    instrs = mains("shuru [ adad x = 5 ] khatam")
    assert instrs[0].column == 9  # 'adad' begins at column 9


# ---------------------------------------------------------------------------
# Instruction formatting
# ---------------------------------------------------------------------------
def test_instruction_str_formats_input_and_call():
    instrs = mains('shuru [ adad v = lo("n: ") ] khatam')
    assert str(instrs[0]) == 'v = input "n: " : adad'

    call_instrs = mains("kaam adad f() [ wapas 1 ] shuru [ dikhao(f()) ] khatam")
    call = next(i for i in call_instrs if i.op is Opcode.CALL)
    assert str(call) == "t1 = call f, 0"


# ---------------------------------------------------------------------------
# End-to-end
# ---------------------------------------------------------------------------
def test_full_program_end_to_end():
    src = (
        "kaam adad jama(adad a, adad b) [\n"
        "    wapas a + b\n"
        "]\n"
        "shuru [\n"
        "    adad n = 5\n"
        "    adad total = 0\n"
        "    ginti (adad i = 0; i < n; i = i + 1) [\n"
        "        total = total + i\n"
        "    ]\n"
        "    agar (total > 10) [\n"
        '        dikhao("bara")\n'
        "    ] warna [\n"
        '        dikhao("chota")\n'
        "    ]\n"
        "    dikhao(jama(n, total))\n"
        "] khatam"
    )
    prog = tac(src)
    assert set(prog.functions) == {"jama"}
    assert prog.functions["jama"].return_type == "adad"
    assert prog.functions["jama"].params == [Var("a"), Var("b")]

    assert ops(prog.main.instructions) == [
        Opcode.ASSIGN,    # n = 5
        Opcode.ASSIGN,    # total = 0
        Opcode.ASSIGN,    # i = 0
        Opcode.LABEL,     # loop head
        Opcode.LT,        # i < n
        Opcode.IF_FALSE,  # exit test
        Opcode.ADD,       # total + i
        Opcode.ASSIGN,    # total = ...
        Opcode.ADD,       # i + 1
        Opcode.ASSIGN,    # i = ...
        Opcode.GOTO,      # back edge
        Opcode.LABEL,     # loop end
        Opcode.GT,        # total > 10
        Opcode.IF_FALSE,  # else branch
        Opcode.PRINT,     # "bara"
        Opcode.GOTO,      # skip else
        Opcode.LABEL,     # else label
        Opcode.PRINT,     # "chota"
        Opcode.LABEL,     # end if
        Opcode.PARAM,     # jama(n, total): param n
        Opcode.PARAM,     # param total
        Opcode.CALL,      # t = call jama, 2
        Opcode.PRINT,     # dikhao(t)
    ]
