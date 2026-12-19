"""Unit tests for the AST node dataclasses."""

from roman_urdu import ast as A


def test_node_stores_position():
    node = A.IntLiteral(line=3, column=7, value=42)
    assert node.line == 3
    assert node.column == 7
    assert node.value == 42


def test_node_equality():
    a = A.Identifier(line=1, column=1, name="x")
    b = A.Identifier(line=1, column=1, name="x")
    c = A.Identifier(line=1, column=1, name="y")
    assert a == b
    assert a != c


def test_position_is_part_of_equality():
    a = A.IntLiteral(line=1, column=1, value=1)
    b = A.IntLiteral(line=1, column=2, value=1)
    assert a != b


def test_isinstance_hierarchy():
    expr = A.IntLiteral(line=1, column=1, value=1)
    decl = A.VarDecl(line=1, column=1, var_type="adad", name="x", value=expr)
    program = A.Program(
        line=1, column=1, functions=[], main=A.Block(line=1, column=1)
    )
    assert isinstance(expr, A.Expr)
    assert isinstance(decl, A.Statement)
    assert isinstance(program, A.Node)


def test_block_defaults_to_empty():
    assert A.Block(line=1, column=1).statements == []


def test_call_defaults_to_no_args():
    assert A.Call(line=1, column=1, name="f").args == []


def test_if_stmt_defaults():
    node = A.IfStmt(
        line=1,
        column=1,
        condition=A.IntLiteral(line=1, column=1, value=1),
        then_block=A.Block(line=1, column=1),
    )
    assert node.elifs == []
    assert node.else_block is None


def test_binary_fields():
    left = A.IntLiteral(line=1, column=1, value=1)
    right = A.IntLiteral(line=1, column=5, value=2)
    node = A.Binary(line=1, column=1, left=left, op="+", right=right)
    assert node.op == "+"
    assert node.left is left
    assert node.right is right
