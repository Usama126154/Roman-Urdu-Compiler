"""Unit tests for parsing valid Roman Urdu programs into an AST."""

import pytest

from roman_urdu import ast as A
from roman_urdu.lexer import Lexer
from roman_urdu.parser import Parser, parse


# ---------------------------------------------------------------------------
# Program structure
# ---------------------------------------------------------------------------
def test_empty_program():
    program = parse("shuru [ ] khatam")
    assert isinstance(program, A.Program)
    assert program.functions == []
    assert program.main.statements == []


def test_parser_consumes_lexer_tokens():
    tokens = Lexer("shuru [ ] khatam").tokenize()
    program = Parser(tokens).parse()
    assert isinstance(program, A.Program)


def test_function_then_main():
    source = (
        "kaam adad jama(adad a, adad b) [\n"
        "    wapas a + b\n"
        "]\n"
        "shuru [\n"
        "    adad nateeja = jama(3, 4)\n"
        "    dikhao(nateeja)\n"
        "]\n"
        "khatam"
    )
    program = parse(source)
    assert len(program.functions) == 1
    fn = program.functions[0]
    assert fn.name == "jama"
    assert fn.return_type == "adad"
    assert [p.name for p in fn.params] == ["a", "b"]
    assert [p.param_type for p in fn.params] == ["adad", "adad"]

    ret = fn.body.statements[0]
    assert isinstance(ret, A.ReturnStmt)
    assert isinstance(ret.value, A.Binary)

    assert len(program.main.statements) == 2
    decl = program.main.statements[0]
    assert isinstance(decl, A.VarDecl)
    assert decl.name == "nateeja"
    assert isinstance(decl.value, A.Call)
    assert decl.value.name == "jama"
    assert isinstance(program.main.statements[1], A.OutputStmt)


def test_khali_return_type():
    program = parse("kaam khali f ( ) [ ] shuru [ ] khatam")
    assert program.functions[0].return_type == "khali"


# ---------------------------------------------------------------------------
# Simple statements
# ---------------------------------------------------------------------------
def test_declaration():
    program = parse("shuru [ adad x = 5 ] khatam")
    decl = program.main.statements[0]
    assert isinstance(decl, A.VarDecl)
    assert decl.var_type == "adad"
    assert decl.name == "x"
    assert decl.value.value == 5


def test_assignment():
    program = parse("shuru [ x = x + 1 ] khatam")
    stmt = program.main.statements[0]
    assert isinstance(stmt, A.Assignment)
    assert stmt.name == "x"
    assert isinstance(stmt.value, A.Binary)


def test_output():
    program = parse("shuru [ dikhao(x) ] khatam")
    stmt = program.main.statements[0]
    assert isinstance(stmt, A.OutputStmt)
    assert isinstance(stmt.value, A.Identifier)


def test_call_statement():
    program = parse("shuru [ foo(1, 2) ] khatam")
    stmt = program.main.statements[0]
    assert isinstance(stmt, A.CallStmt)
    assert stmt.call.name == "foo"
    assert [a.value for a in stmt.call.args] == [1, 2]


def test_input_expression():
    program = parse('shuru [ adad x = lo("num: ") ] khatam')
    decl = program.main.statements[0]
    assert isinstance(decl.value, A.Input)
    assert decl.value.prompt == "num: "


# ---------------------------------------------------------------------------
# Literals
# ---------------------------------------------------------------------------
def test_literals():
    assert parse("shuru [ adad a = 5 ] khatam").main.statements[0].value.value == 5
    assert (
        parse('shuru [ jumla b = "hi" ] khatam').main.statements[0].value.value
        == "hi"
    )
    assert (
        parse("shuru [ harf c = 'Z' ] khatam").main.statements[0].value.value == "Z"
    )


# ---------------------------------------------------------------------------
# Control flow
# ---------------------------------------------------------------------------
def test_if_elif_else():
    source = (
        "shuru [ agar ( x ) [ ] "
        "warna_agar ( y ) [ ] "
        "warna_agar ( z ) [ ] "
        "warna [ ] ] khatam"
    )
    stmt = parse(source).main.statements[0]
    assert isinstance(stmt, A.IfStmt)
    assert len(stmt.elifs) == 2
    assert stmt.else_block is not None


def test_if_without_else():
    source = "shuru [ agar ( x ) [ ] ] khatam"
    stmt = parse(source).main.statements[0]
    assert isinstance(stmt, A.IfStmt)
    assert stmt.elifs == []
    assert stmt.else_block is None


def test_while():
    source = "shuru [ dohrao ( i < 5 ) [ dikhao(i) ] ] khatam"
    stmt = parse(source).main.statements[0]
    assert isinstance(stmt, A.WhileStmt)
    assert isinstance(stmt.body, A.Block)
    assert isinstance(stmt.body.statements[0], A.OutputStmt)


def test_for_with_declaration_init():
    source = "shuru [ ginti ( adad i = 0; i < 5; i = i + 1 ) [ dikhao(i) ] ] khatam"
    stmt = parse(source).main.statements[0]
    assert isinstance(stmt, A.ForStmt)
    assert isinstance(stmt.init, A.VarDecl)
    assert isinstance(stmt.condition, A.Binary)
    assert isinstance(stmt.update, A.Assignment)
    assert isinstance(stmt.body, A.Block)


def test_for_with_assignment_init():
    source = "shuru [ ginti ( j = 0; j < 3; j = j + 1 ) [ ] ] khatam"
    stmt = parse(source).main.statements[0]
    assert isinstance(stmt, A.ForStmt)
    assert isinstance(stmt.init, A.Assignment)


def test_nested_blocks():
    source = "shuru [ agar ( 1 ) [ agar ( 0 ) [ ] ] ] khatam"
    outer = parse(source).main.statements[0]
    assert isinstance(outer, A.IfStmt)
    inner = outer.then_block.statements[0]
    assert isinstance(inner, A.IfStmt)


# ---------------------------------------------------------------------------
# Return statements (including the documented grammar limitation)
# ---------------------------------------------------------------------------
def test_return_with_value():
    program = parse("kaam adad f ( ) [ wapas 1 ] shuru [ ] khatam")
    ret = program.functions[0].body.statements[0]
    assert isinstance(ret, A.ReturnStmt)
    assert ret.value.value == 1


def test_bare_return_before_closing_bracket():
    program = parse("kaam khali f ( ) [ wapas ] shuru [ ] khatam")
    ret = program.functions[0].body.statements[0]
    assert isinstance(ret, A.ReturnStmt)
    assert ret.value is None


def test_bare_return_followed_by_non_expression_statement():
    # 'adad' cannot start an expression, so 'wapas' stays bare and the
    # declaration is parsed as a separate statement.
    program = parse("kaam khali f ( ) [ wapas adad x = 5 ] shuru [ ] khatam")
    body = program.functions[0].body.statements
    assert isinstance(body[0], A.ReturnStmt)
    assert body[0].value is None
    assert isinstance(body[1], A.VarDecl)


def test_identifier_after_return_is_the_value():
    # Documented limitation: an identifier immediately after 'wapas' is
    # greedily parsed as the return expression.
    program = parse("kaam adad f ( ) [ wapas x ] shuru [ ] khatam")
    ret = program.functions[0].body.statements[0]
    assert isinstance(ret.value, A.Identifier)
    assert ret.value.name == "x"


# ---------------------------------------------------------------------------
# Position tracking
# ---------------------------------------------------------------------------
def test_statement_positions():
    program = parse("shuru [\n    adad x = 5\n] khatam")
    decl = program.main.statements[0]
    assert decl.line == 2
    assert decl.column == 5
