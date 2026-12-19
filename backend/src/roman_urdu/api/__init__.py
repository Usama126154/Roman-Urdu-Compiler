"""HTTP API and serialisation layer for the Roman Urdu Compiler (Phase 6).

This package wraps the Phase 1-5 compiler as a small JSON service. It never
modifies the compiler itself: the pipeline is orchestrated exactly as the
individual stages expose it, and the semantic symbol table is recovered by
subclassing (see :mod:`roman_urdu.api.symbols_view`).
"""

from .serializers import (
    ast_to_json,
    error_to_json,
    execution_to_json,
    tac_to_json,
    token_to_json,
    tokens_to_json,
)
from .service import (
    MAX_SOURCE_LENGTH,
    SERVICE_NAME,
    STAGES,
    CompilationLimitError,
    InternalCompilerError,
    compile_source,
)
from .symbols_view import (
    RecordingAnalyzer,
    RecordingSymbolTable,
    ScopeRecord,
    VariableRecord,
    symbols_to_json,
)

__all__ = [
    "SERVICE_NAME",
    "STAGES",
    "MAX_SOURCE_LENGTH",
    "compile_source",
    "CompilationLimitError",
    "InternalCompilerError",
    "RecordingAnalyzer",
    "RecordingSymbolTable",
    "ScopeRecord",
    "VariableRecord",
    "symbols_to_json",
    "token_to_json",
    "tokens_to_json",
    "ast_to_json",
    "tac_to_json",
    "execution_to_json",
    "error_to_json",
]
