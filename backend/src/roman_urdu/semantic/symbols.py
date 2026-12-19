"""Symbol table for the Roman Urdu semantic analyzer.

The symbol table tracks variables across lexically nested ``[ ]`` scopes.
Functions live in a separate namespace (see
:class:`~roman_urdu.semantic.symbols.FunctionSymbol`) because the grammar
already distinguishes ``name`` from ``name(`` syntactically.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Symbol:
    """A declared variable."""

    name: str
    type: str
    line: int
    column: int


@dataclass(frozen=True)
class FunctionSymbol:
    """A declared function signature."""

    name: str
    return_type: str
    params: Tuple[Tuple[str, str], ...]
    line: int
    column: int

    @property
    def arity(self) -> int:
        return len(self.params)

    def param_type(self, index: int) -> str:
        return self.params[index][1]


class Scope:
    """A single lexical scope holding its own local symbols."""

    def __init__(self, parent: Optional["Scope"] = None) -> None:
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}

    def define(self, symbol: Symbol) -> bool:
        """Declare *symbol* locally. Returns ``False`` on redeclaration."""
        if symbol.name in self.symbols:
            return False
        self.symbols[symbol.name] = symbol
        return True

    def lookup_local(self, name: str) -> Optional[Symbol]:
        return self.symbols.get(name)

    def lookup(self, name: str) -> Optional[Symbol]:
        scope: Optional[Scope] = self
        while scope is not None:
            found = scope.symbols.get(name)
            if found is not None:
                return found
            scope = scope.parent
        return None


class SymbolTable:
    """A stack of nested scopes with variable lookup."""

    def __init__(self) -> None:
        self._scopes: List[Scope] = [Scope(parent=None)]

    def push(self) -> None:
        self._scopes.append(Scope(parent=self._scopes[-1]))

    def pop(self) -> None:
        if len(self._scopes) == 1:
            raise RuntimeError("cannot pop the root scope")
        self._scopes.pop()

    def declare(self, symbol: Symbol) -> bool:
        """Declare *symbol* in the current scope. Returns ``False`` if a
        variable with the same name already exists in this scope."""
        return self._scopes[-1].define(symbol)

    def lookup(self, name: str) -> Optional[Symbol]:
        """Look up *name* in the current scope and all enclosing scopes."""
        return self._scopes[-1].lookup(name)

    def lookup_local(self, name: str) -> Optional[Symbol]:
        return self._scopes[-1].lookup_local(name)

    @property
    def depth(self) -> int:
        return len(self._scopes)
