"""Abstract Syntax Tree (AST) node definitions for the Roman Urdu compiler.

Every node carries the 1-based ``line`` and ``column`` of the source position
it originated from, for accurate diagnostics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


# ---------------------------------------------------------------------------
# Base classes
# ---------------------------------------------------------------------------
@dataclass
class Node:
    """Base class for every AST node."""

    line: int
    column: int


@dataclass
class Expr(Node):
    """Base class for expression nodes."""


@dataclass
class Statement(Node):
    """Base class for statement nodes."""


# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------
@dataclass
class IntLiteral(Expr):
    value: int


@dataclass
class StringLiteral(Expr):
    value: str


@dataclass
class CharLiteral(Expr):
    value: str


@dataclass
class Identifier(Expr):
    name: str


@dataclass
class Call(Expr):
    name: str
    args: List[Expr] = field(default_factory=list)


@dataclass
class Input(Expr):
    """``lo("prompt")`` input expression."""

    prompt: str


@dataclass
class Unary(Expr):
    """Unary operation: logical ``nahi`` or arithmetic negation ``-``."""

    op: str
    operand: Expr


@dataclass
class Binary(Expr):
    """Binary operation (arithmetic, comparison or logical)."""

    left: Expr
    op: str
    right: Expr


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
@dataclass
class Block(Node):
    """A ``[ ... ]`` block; also creates a new scope."""

    statements: List[Statement] = field(default_factory=list)


@dataclass
class Param(Node):
    name: str
    param_type: str


# ---------------------------------------------------------------------------
# Statements
# ---------------------------------------------------------------------------
@dataclass
class VarDecl(Statement):
    var_type: str
    name: str
    value: Expr


@dataclass
class Assignment(Statement):
    name: str
    value: Expr


@dataclass
class OutputStmt(Statement):
    """``dikhao(expr)`` print statement."""

    value: Expr


@dataclass
class IfStmt(Statement):
    condition: Expr
    then_block: Block
    elifs: List[Tuple[Expr, Block]] = field(default_factory=list)
    else_block: Optional[Block] = None


@dataclass
class WhileStmt(Statement):
    condition: Expr
    body: Block


@dataclass
class ForStmt(Statement):
    init: Statement
    condition: Expr
    update: Assignment
    body: Block


@dataclass
class ReturnStmt(Statement):
    value: Optional[Expr] = None


@dataclass
class CallStmt(Statement):
    """A function call used as a statement."""

    call: Call


# ---------------------------------------------------------------------------
# Program
# ---------------------------------------------------------------------------
@dataclass
class FunctionDef(Node):
    name: str
    return_type: str
    params: List[Param]
    body: Block


@dataclass
class Program(Node):
    functions: List[FunctionDef]
    main: Block
