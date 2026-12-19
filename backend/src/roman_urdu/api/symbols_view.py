"""Non-invasive scope recording for the semantic analyzer (Phase 6).

Phase 5 does not retain the symbol table: the analyzer pushes and pops every
scope symmetrically, so :class:`~roman_urdu.semantic.analyzer.SemanticResult`
only exposes ``errors`` and ``functions`` and the variables are gone by the
time ``analyze()`` returns.

This module records the **actual** scopes created during analysis without
reimplementing or modifying any Phase 1-5 logic. It subclasses both
:class:`~roman_urdu.semantic.symbols.SymbolTable` and
:class:`~roman_urdu.semantic.analyzer.SemanticAnalyzer` and overrides only
*public* methods, delegating all real work back to ``super()``.

Verified scope-creating call sites in ``semantic/analyzer.py``:

* ``analyze`` -> ``_check_block(program.main)``          -> the ``main`` scope
* ``_check_function`` (push before the param loop)        -> the parameter scope
* ``_check_block``                                        -> every ``[ ]`` scope
* ``_check_for`` (push before the initializer)            -> the ``ginti`` scope

Because the parent class dispatches through ``self`` (``self._check_block``,
``self._check_function``, ``self._check_for``, ``self.symbols.push``), these
overrides are reached without touching the original implementation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Tuple

from ..ast import nodes as ast
from ..semantic.analyzer import SemanticAnalyzer, SemanticResult
from ..semantic.symbols import FunctionSymbol, Symbol, SymbolTable

__all__ = [
    "ScopeRecord",
    "VariableRecord",
    "RecordingSymbolTable",
    "RecordingAnalyzer",
    "collect_block_labels",
    "symbols_to_json",
]

# Scope kinds.
_KIND_GLOBAL = "global"
_KIND_FUNCTION = "function"  # the parameter scope of a function
_KIND_FUNCTION_BODY = "function-body"
_KIND_MAIN = "main"
_KIND_BRANCH = "branch"  # agar / warna_agar / warna
_KIND_LOOP = "loop"  # the dedicated ginti loop scope
_KIND_LOOP_BODY = "loop-body"  # the body block of ginti / dohrao
_KIND_BLOCK = "block"  # fallback only

_ROOT_ID = 0


@dataclass
class VariableRecord:
    """A variable (or parameter) recorded in the scope that declared it."""

    name: str
    type: str
    kind: str  # "parameter" | "variable"
    line: int
    column: int


@dataclass
class ScopeRecord:
    """A single lexical scope that existed during semantic analysis."""

    id: int
    label: str
    kind: str
    parent_id: Optional[int]
    line: Optional[int]
    column: Optional[int]
    variables: List[VariableRecord] = field(default_factory=list)


class RecordingSymbolTable(SymbolTable):
    """A :class:`SymbolTable` that remembers every scope it ever opened.

    It overrides only the public ``push``/``pop``/``declare`` methods and never
    reaches into the parent's private ``_scopes`` list.
    """

    def __init__(self) -> None:
        super().__init__()
        self.records: List[ScopeRecord] = []
        self._open: List[ScopeRecord] = []
        self._pending: Optional[Tuple[str, str, Optional[int], Optional[int]]] = None
        self._next_id = _ROOT_ID + 1

        root = ScopeRecord(
            id=_ROOT_ID,
            label="global",
            kind=_KIND_GLOBAL,
            parent_id=None,
            line=None,
            column=None,
        )
        self.records.append(root)
        self._open.append(root)

    # ------------------------------------------------------------------
    # Label plumbing
    # ------------------------------------------------------------------
    def set_pending_label(
        self,
        label: str,
        kind: str,
        line: Optional[int] = None,
        column: Optional[int] = None,
    ) -> None:
        """Describe the scope that the *next* ``push()`` will open."""
        self._pending = (label, kind, line, column)

    # ------------------------------------------------------------------
    # SymbolTable overrides
    # ------------------------------------------------------------------
    def push(self) -> None:
        parent = self._open[-1]
        if self._pending is not None:
            label, kind, line, column = self._pending
        else:
            label, kind, line, column = (
                f"scope {self._next_id}",
                _KIND_BLOCK,
                None,
                None,
            )
        self._pending = None

        super().push()

        record = ScopeRecord(
            id=self._next_id,
            label=label,
            kind=kind,
            parent_id=parent.id,
            line=line,
            column=column,
        )
        self._next_id += 1
        self.records.append(record)
        self._open.append(record)

    def pop(self) -> None:
        super().pop()
        self._open.pop()

    def declare(self, symbol: Symbol) -> bool:
        declared = super().declare(symbol)
        if declared:
            current = self._open[-1]
            kind = "parameter" if current.kind == _KIND_FUNCTION else "variable"
            current.variables.append(
                VariableRecord(
                    name=symbol.name,
                    type=symbol.type,
                    kind=kind,
                    line=symbol.line,
                    column=symbol.column,
                )
            )
        return declared


def _collect_block_labels(program: ast.Program) -> Dict[int, Tuple[str, str]]:
    """Map ``id(block)`` to a human-readable ``(label, kind)`` pair.

    This is a read-only walk of the parsed program; it performs no analysis.
    Labels carry the block's source line so that repeated constructs (two
    ``agar`` blocks, nested loops, ...) stay distinguishable.
    """
    labels: Dict[int, Tuple[str, str]] = {}

    def visit_block(block: ast.Block) -> None:
        for statement in block.statements:
            visit_statement(statement)

    def visit_statement(statement: ast.Statement) -> None:
        if isinstance(statement, ast.IfStmt):
            labels[id(statement.then_block)] = (
                f"agar @L{statement.then_block.line}",
                _KIND_BRANCH,
            )
            visit_block(statement.then_block)
            for _condition, elif_block in statement.elifs:
                labels[id(elif_block)] = (
                    f"warna_agar @L{elif_block.line}",
                    _KIND_BRANCH,
                )
                visit_block(elif_block)
            if statement.else_block is not None:
                labels[id(statement.else_block)] = (
                    f"warna @L{statement.else_block.line}",
                    _KIND_BRANCH,
                )
                visit_block(statement.else_block)
        elif isinstance(statement, ast.WhileStmt):
            labels[id(statement.body)] = (
                f"dohrao @L{statement.body.line}",
                _KIND_LOOP_BODY,
            )
            visit_block(statement.body)
        elif isinstance(statement, ast.ForStmt):
            labels[id(statement.body)] = (
                f"ginti body @L{statement.body.line}",
                _KIND_LOOP_BODY,
            )
            visit_block(statement.body)

    labels[id(program.main)] = ("main", _KIND_MAIN)
    for function in program.functions:
        labels[id(function.body)] = (
            f"function {function.name} body",
            _KIND_FUNCTION_BODY,
        )
    for function in program.functions:
        visit_block(function.body)
    visit_block(program.main)
    return labels


class RecordingAnalyzer(SemanticAnalyzer):
    """A :class:`SemanticAnalyzer` that records the scopes it creates.

    ``analyze`` is *not* reimplemented: the pre-computed block labels are
    attached first and the real work is delegated to ``super().analyze``.
    """

    def __init__(self) -> None:
        super().__init__()
        self.symbols = RecordingSymbolTable()
        self._block_labels: Dict[int, Tuple[str, str]] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def analyze(self, program: ast.Program) -> SemanticResult:
        self._block_labels = _collect_block_labels(program)
        return super().analyze(program)

    # ------------------------------------------------------------------
    # Region tagging (delegating overrides)
    # ------------------------------------------------------------------
    def _check_function(self, function: ast.FunctionDef) -> None:
        params = ", ".join(f"{p.param_type} {p.name}" for p in function.params)
        self.symbols.set_pending_label(
            f"function {function.name}({params})",
            _KIND_FUNCTION,
            function.line,
            function.column,
        )
        super()._check_function(function)

    def _check_for(self, statement: ast.ForStmt) -> None:
        self.symbols.set_pending_label(
            "ginti", _KIND_LOOP, statement.line, statement.column
        )
        super()._check_for(statement)

    def _check_block(self, block: ast.Block) -> None:
        label, kind = self._block_labels.get(
            id(block), (f"block @L{block.line}", _KIND_BLOCK)
        )
        self.symbols.set_pending_label(label, kind, block.line, block.column)
        super()._check_block(block)


# ---------------------------------------------------------------------------
# Serialisation
# ---------------------------------------------------------------------------
def symbols_to_json(
    table: RecordingSymbolTable,
    functions: Mapping[str, FunctionSymbol],
) -> Dict[str, object]:
    """Serialise the recorded scopes plus the function signatures."""
    return {
        "scopes": [
            {
                "id": record.id,
                "label": record.label,
                "kind": record.kind,
                "parentId": record.parent_id,
                "line": record.line,
                "column": record.column,
                "variables": [
                    {
                        "name": variable.name,
                        "type": variable.type,
                        "kind": variable.kind,
                        "line": variable.line,
                        "column": variable.column,
                    }
                    for variable in record.variables
                ],
            }
            for record in table.records
        ],
        "functions": [
            {
                "name": function.name,
                "returnType": function.return_type,
                "arity": function.arity,
                "params": [
                    {"name": name, "type": param_type}
                    for name, param_type in function.params
                ],
                "line": function.line,
                "column": function.column,
            }
            for function in functions.values()
        ],
    }
