"""Semantic analysis stage (symbol tables, scope and type checking)."""

from .analyzer import SemanticAnalyzer, SemanticResult, analyze
from .symbols import FunctionSymbol, Scope, Symbol, SymbolTable

__all__ = [
    "SemanticAnalyzer",
    "SemanticResult",
    "analyze",
    "Symbol",
    "FunctionSymbol",
    "Scope",
    "SymbolTable",
]
