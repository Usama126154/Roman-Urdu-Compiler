"""Compilation service: runs the whole Roman Urdu pipeline and keeps artifacts.

The Compiler phases 1-5 are used **as-is**; this module only orchestrates them.
Each call builds fresh analyzer/interpreter objects, so every request is fully
independent and the service is safe to use from a threaded HTTP server.

Artifact policy (an error never discards artifacts produced upstream):

===============  ========  =====  =============  =====  ==========
failing stage    tokens    ast    symbolTable    tac    execution
===============  ========  =====  =============  =====  ==========
lexer            partial   -      -              -      -
parser           full      -      -              -      -
semantic         full      full   full           -      -
codegen          full      full   full           -      -
runtime          full      full   full           full   unavailable
success          full      full   full           full   full
===============  ========  =====  =============  =====  ==========
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..errors.errors import RomanUrduError, LexicalError, ParseError, RomanUrduRuntimeError
from ..interpreter import Interpreter
from ..ir.generator import generate
from ..lexer.lexer import Lexer
from ..lexer.token import Token, TokenType
from ..parser import Parser
from .serializers import (
    ast_to_json,
    error_to_json,
    execution_to_json,
    tac_to_json,
    tokens_to_json,
)
from .symbols_view import RecordingAnalyzer, symbols_to_json

__all__ = [
    "SERVICE_NAME",
    "STAGES",
    "MAX_SOURCE_LENGTH",
    "CompilationLimitError",
    "InternalCompilerError",
    "compile_source",
    "internal_error_payload",
]

SERVICE_NAME = "Roman Urdu Compiler"

#: The ordered pipeline stages, used as the ``stage`` field of a response.
STAGES = ("lexer", "parser", "semantic", "codegen", "execution")

#: Hard limit on the size of a submitted source program (characters).
MAX_SOURCE_LENGTH = 100_000

_PARTIAL_OUTPUT_NOTE = (
    "Execution stopped with a runtime error; output produced before the error "
    "is not available."
)


class CompilationLimitError(RomanUrduError):
    """A program exceeded Python's recursion limit while being compiled."""

    kind = "RecursionError"


class InternalCompilerError(RomanUrduError):
    """An unexpected non-user exception escaped the pipeline."""

    kind = "InternalError"


def _response(
    *,
    stage: str,
    execute: bool,
    tokens: Optional[List[Dict[str, Any]]] = None,
    tree: Optional[Dict[str, Any]] = None,
    symbol_table: Optional[Dict[str, Any]] = None,
    tac: Optional[Dict[str, Any]] = None,
    execution: Optional[Dict[str, Any]] = None,
    errors: Optional[List[BaseException]] = None,
) -> Dict[str, Any]:
    serialised_errors = [error_to_json(error) for error in (errors or [])]
    return {
        "ok": not serialised_errors,
        "execute": execute,
        "stage": stage,
        "tokens": tokens,
        "ast": tree,
        "symbolTable": symbol_table,
        "tac": tac,
        "execution": execution,
        "errors": serialised_errors,
    }


def _depth_error() -> CompilationLimitError:
    return CompilationLimitError("Program is too deeply nested to compile.")


def _unavailable_execution() -> Dict[str, Any]:
    """The ``execution`` payload used when a runtime error aborted the program.

    The interpreter only exposes its captured output on success and its
    buffered output is deliberately not read (it is private state), so partial
    output is reported as unavailable rather than guessed at.
    """
    return {
        "output": None,
        "steps": None,
        "returnValue": None,
        "returnType": None,
        "partialOutputAvailable": False,
        "note": _PARTIAL_OUTPUT_NOTE,
    }


def _lex(source: str) -> "tuple[List[Token], Optional[LexicalError]]":
    """Scan *source* one token at a time.

    ``Lexer.tokenize()`` aborts on the first error, so driving the public
    ``next_token()`` directly lets us keep every token produced before the
    error. Each returned token consumes at least one character, so the loop is
    bounded by the source length.
    """
    lexer = Lexer(source)
    tokens: List[Token] = []
    error: Optional[LexicalError] = None

    for _ in range(len(source) + 2):
        try:
            token = lexer.next_token()
        except LexicalError as caught:
            error = caught
            break
        tokens.append(token)
        if token.type is TokenType.EOF:
            break

    return tokens, error


def compile_source(
    source: str,
    *,
    stdin: Optional[str] = None,
    execute: bool = False,
) -> Dict[str, Any]:
    """Run the pipeline over *source* and return a JSON-ready response.

    ``execute`` defaults to ``False`` (compile only); pass ``True`` to also
    run the generated TAC with *stdin* used as the pre-supplied input lines.
    """
    # --- Stage 1: lexical analysis -------------------------------------
    tokens, lexical_error = _lex(source)
    tokens_json = tokens_to_json(tokens)
    if lexical_error is not None:
        return _response(
            stage="lexer",
            execute=execute,
            tokens=tokens_json,
            errors=[lexical_error],
        )

    # --- Stage 2: syntax analysis --------------------------------------
    try:
        program = Parser(tokens).parse()
    except RecursionError:
        return _response(
            stage="parser", execute=execute, tokens=tokens_json, errors=[_depth_error()]
        )
    except ParseError as error:
        return _response(
            stage="parser", execute=execute, tokens=tokens_json, errors=[error]
        )
    tree_json = ast_to_json(program)

    # --- Stage 3: semantic analysis ------------------------------------
    analyzer = RecordingAnalyzer()
    try:
        semantic_result = analyzer.analyze(program)
    except RecursionError:
        return _response(
            stage="semantic",
            execute=execute,
            tokens=tokens_json,
            tree=tree_json,
            errors=[_depth_error()],
        )
    symbols_json = symbols_to_json(analyzer.symbols, semantic_result.functions)

    if not semantic_result.ok:
        return _response(
            stage="semantic",
            execute=execute,
            tokens=tokens_json,
            tree=tree_json,
            symbol_table=symbols_json,
            errors=list(semantic_result.errors),
        )

    # --- Stage 4: code generation --------------------------------------
    try:
        tac = generate(program)
    except RecursionError:
        return _response(
            stage="codegen",
            execute=execute,
            tokens=tokens_json,
            tree=tree_json,
            symbol_table=symbols_json,
            errors=[_depth_error()],
        )
    tac_json = tac_to_json(tac)

    if not execute:
        return _response(
            stage="codegen",
            execute=False,
            tokens=tokens_json,
            tree=tree_json,
            symbol_table=symbols_json,
            tac=tac_json,
        )

    # --- Stage 5: execution --------------------------------------------
    lines = stdin.splitlines() if stdin else []
    try:
        result = Interpreter(lines).interpret(tac)
    except RecursionError:
        return _response(
            stage="execution",
            execute=True,
            tokens=tokens_json,
            tree=tree_json,
            symbol_table=symbols_json,
            tac=tac_json,
            execution=_unavailable_execution(),
            errors=[_depth_error()],
        )
    except RomanUrduRuntimeError as error:
        return _response(
            stage="execution",
            execute=True,
            tokens=tokens_json,
            tree=tree_json,
            symbol_table=symbols_json,
            tac=tac_json,
            execution=_unavailable_execution(),
            errors=[error],
        )

    return _response(
        stage="execution",
        execute=True,
        tokens=tokens_json,
        tree=tree_json,
        symbol_table=symbols_json,
        tac=tac_json,
        execution=execution_to_json(result),
    )


def internal_error_payload(error: BaseException) -> Dict[str, Any]:
    """Build the response body for a genuinely unexpected internal failure."""
    return _response(
        stage="internal",
        execute=False,
        errors=[
            InternalCompilerError(
                f"Internal compiler error ({type(error).__name__})."
            )
        ],
    )
