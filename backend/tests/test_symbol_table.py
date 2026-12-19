"""Unit tests for the semantic symbol table."""

import pytest

from roman_urdu.semantic import Scope, Symbol, SymbolTable


def sym(name, type_="adad", line=1, column=1):
    return Symbol(name, type_, line, column)


def test_declare_and_lookup_in_current_scope():
    table = SymbolTable()
    assert table.declare(sym("x")) is True
    found = table.lookup("x")
    assert found is not None
    assert found.name == "x"
    assert found.type == "adad"


def test_declare_returns_false_on_redeclaration_in_same_scope():
    table = SymbolTable()
    table.declare(sym("x"))
    assert table.declare(sym("x", type_="jumla")) is False
    # the original declaration is preserved
    assert table.lookup("x").type == "adad"


def test_lookup_walks_up_to_parent_scopes():
    table = SymbolTable()
    table.declare(sym("outer"))
    table.push()
    found = table.lookup("outer")
    assert found is not None and found.name == "outer"


def test_lookup_does_not_see_child_scope_symbols():
    table = SymbolTable()
    table.push()
    table.declare(sym("inner"))
    table.pop()
    assert table.lookup("inner") is None


def test_shadowing_in_inner_scope_allowed():
    table = SymbolTable()
    table.declare(sym("x", type_="adad"))
    table.push()
    assert table.declare(sym("x", type_="jumla")) is True
    assert table.lookup("x").type == "jumla"
    table.pop()
    assert table.lookup("x").type == "adad"


def test_depth_tracks_push_and_pop():
    table = SymbolTable()
    assert table.depth == 1
    table.push()
    assert table.depth == 2
    table.pop()
    assert table.depth == 1


def test_cannot_pop_root_scope():
    table = SymbolTable()
    with pytest.raises(RuntimeError):
        table.pop()


def test_scope_lookup_local_only():
    parent = Scope()
    parent.define(sym("x"))
    child = Scope(parent=parent)
    child.define(sym("y"))
    assert child.lookup_local("x") is None
    assert child.lookup("x") is not None
