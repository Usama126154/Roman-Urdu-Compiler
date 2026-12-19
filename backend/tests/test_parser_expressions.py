"""Unit tests for operator precedence and associativity in the parser."""

from roman_urdu import ast as A
from roman_urdu.parser import parse


def expr_ast(source: str) -> A.Expr:
    program = parse(f"shuru [ adad __r = {source} ] khatam")
    return program.main.statements[0].value


def shape(node):
    """Reduce an expression to a comparable nested tuple."""
    if isinstance(node, A.Binary):
        return ("bin", node.op, shape(node.left), shape(node.right))
    if isinstance(node, A.Unary):
        return ("un", node.op, shape(node.operand))
    if isinstance(node, A.IntLiteral):
        return node.value
    if isinstance(node, A.Identifier):
        return node.name
    if isinstance(node, A.Call):
        return ("call", node.name, tuple(shape(a) for a in node.args))
    if isinstance(node, A.Input):
        return ("lo", node.prompt)
    if isinstance(node, A.StringLiteral):
        return ("str", node.value)
    if isinstance(node, A.CharLiteral):
        return ("char", node.value)
    raise TypeError(f"Unexpected node: {node!r}")


def test_multiplication_binds_tighter_than_addition():
    assert shape(expr_ast("1 + 2 * 3")) == ("bin", "+", 1, ("bin", "*", 2, 3))


def test_addition_is_left_associative():
    assert shape(expr_ast("1 - 2 - 3")) == ("bin", "-", ("bin", "-", 1, 2), 3)


def test_mixed_additive_multiplicative_precedence():
    assert shape(expr_ast("1 + 2 * 3 - 4")) == (
        "bin",
        "-",
        ("bin", "+", 1, ("bin", "*", 2, 3)),
        4,
    )


def test_and_binds_tighter_than_or():
    assert shape(expr_ast("a aur b ya c")) == (
        "bin",
        "ya",
        ("bin", "aur", "a", "b"),
        "c",
    )


def test_logical_binds_lower_than_comparison():
    assert shape(expr_ast("a == b aur c")) == (
        "bin",
        "aur",
        ("bin", "==", "a", "b"),
        "c",
    )


def test_relational_binds_tighter_than_equality():
    assert shape(expr_ast("a < b == c")) == (
        "bin",
        "==",
        ("bin", "<", "a", "b"),
        "c",
    )


def test_equality_is_left_associative():
    assert shape(expr_ast("a == b != c")) == (
        "bin",
        "!=",
        ("bin", "==", "a", "b"),
        "c",
    )


def test_nahi_is_right_associative():
    assert shape(expr_ast("nahi nahi x")) == ("un", "nahi", ("un", "nahi", "x"))


def test_unary_minus_binds_tighter_than_multiplication():
    assert shape(expr_ast("- a * b")) == ("bin", "*", ("un", "-", "a"), "b")


def test_unary_minus_after_addition():
    assert shape(expr_ast("a + - b")) == ("bin", "+", "a", ("un", "-", "b"))


def test_parentheses_override_precedence():
    assert shape(expr_ast("( 1 + 2 ) * 3")) == (
        "bin",
        "*",
        ("bin", "+", 1, 2),
        3,
    )


def test_call_expression_arguments():
    assert shape(expr_ast("jama(1, 2)")) == ("call", "jama", (1, 2))
