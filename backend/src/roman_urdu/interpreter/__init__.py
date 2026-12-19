"""TAC interpreter / execution engine (Phase 5).

Provides an iterative interpreter for the flat three-address code produced by
:mod:`roman_urdu.ir.generator`.
"""

from .executor import (
    ExecutionResult,
    Interpreter,
    SemanticAnalysisError,
    interpret,
    run,
)

__all__ = [
    "Interpreter",
    "ExecutionResult",
    "SemanticAnalysisError",
    "interpret",
    "run",
]
