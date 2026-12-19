"""Phase 6 tests: the compilation service and its artifact preservation rules.

The service orchestrates the unmodified Phase 1-5 pipeline. The central
guarantee under test is that a failure never discards artifacts produced by an
earlier stage (tokens -> AST -> symbol table -> TAC), and that ``execute``
defaults to compile-only.
"""

import json

from roman_urdu.api.service import (
    MAX_SOURCE_LENGTH,
    SERVICE_NAME,
    STAGES,
    compile_source,
)

VALID = """\
kaam adad jama(adad a, adad b) [
    wapas a + b
]

shuru [
    adad n = jama(3, 4)
    dikhao(n)
]
khatam
"""

INPUT_PROGRAM = """\
shuru [
    adad umar = lo("Apni umar likhein: ")
    dikhao(umar)
]
khatam
"""

RUNTIME_ERROR = """\
shuru [
    dikhao("shuru")
    adad x = 10 / 0
    dikhao(x)
]
khatam
"""


# ---------------------------------------------------------------------------
# Success paths
# ---------------------------------------------------------------------------
def test_compile_only_returns_every_artifact_but_no_execution():
    payload = compile_source(VALID)

    assert payload["ok"] is True
    assert payload["errors"] == []
    assert payload["stage"] == "codegen"
    assert payload["execute"] is False
    assert payload["tokens"]
    assert payload["ast"]["node"] == "Program"
    assert payload["symbolTable"]["scopes"]
    assert payload["tac"]["main"]["instructions"]
    assert payload["execution"] is None


def test_execute_defaults_to_false():
    assert compile_source(VALID)["execute"] is False
    assert compile_source(VALID, execute=False)["execute"] is False


def test_run_executes_and_returns_the_output():
    payload = compile_source(VALID, execute=True)

    assert payload["ok"] is True
    assert payload["stage"] == "execution"
    assert payload["execute"] is True

    execution = payload["execution"]
    assert execution["output"] == "7\n"
    assert execution["steps"] > 0
    assert execution["returnType"] == "khali"
    assert execution["partialOutputAvailable"] is True
    assert execution["note"] is None


def test_stdin_lines_are_supplied_to_lo():
    payload = compile_source(INPUT_PROGRAM, stdin="5", execute=True)

    assert payload["ok"] is True
    assert payload["execution"]["output"] == "Apni umar likhein: 5\n"


def test_stdin_is_consumed_one_line_per_read():
    source = """\
shuru [
    adad a = lo("a: ")
    adad b = lo("b: ")
    dikhao(a + b)
]
khatam
"""
    payload = compile_source(source, stdin="2\n3\n", execute=True)

    assert payload["ok"] is True
    assert payload["execution"]["output"] == "a: b: 5\n"


def test_missing_stdin_reports_a_runtime_error_instead_of_blocking():
    payload = compile_source(INPUT_PROGRAM, execute=True)

    assert payload["ok"] is False
    assert payload["stage"] == "execution"
    assert payload["errors"][0]["kind"] == "RomanUrduRuntimeError"


def test_compile_only_never_executes_a_failing_program():
    payload = compile_source(RUNTIME_ERROR, execute=False)

    assert payload["ok"] is True
    assert payload["stage"] == "codegen"
    assert payload["tac"] is not None
    assert payload["execution"] is None


# ---------------------------------------------------------------------------
# Lexical errors (partial tokens are preserved)
# ---------------------------------------------------------------------------
def test_lexical_error_stage_and_position():
    source = "shuru [\n    adad x = @\n]\nkhatam\n"
    payload = compile_source(source)

    assert payload["ok"] is False
    assert payload["stage"] == "lexer"
    assert payload["ast"] is None
    assert payload["symbolTable"] is None
    assert payload["tac"] is None
    assert payload["execution"] is None

    assert len(payload["errors"]) == 1
    error = payload["errors"][0]
    assert error["kind"] == "LexicalError"
    assert error["message"] == "Unexpected character '@'"
    assert error["line"] == 2
    assert error["column"] == 14


def test_lexical_error_preserves_the_tokens_scanned_before_it():
    source = "shuru [\n    adad x = @\n]\nkhatam\n"
    payload = compile_source(source)

    assert [token["lexeme"] for token in payload["tokens"]] == [
        "shuru",
        "[",
        "adad",
        "x",
        "=",
    ]
    assert payload["tokens"][-1]["type"] == "ASSIGN"


def test_lexical_error_on_the_first_character_yields_no_tokens():
    payload = compile_source("@")

    assert payload["stage"] == "lexer"
    assert payload["tokens"] == []
    assert payload["errors"][0]["column"] == 1


# ---------------------------------------------------------------------------
# Parse errors
# ---------------------------------------------------------------------------
def test_parse_error_keeps_all_tokens_but_no_ast():
    payload = compile_source("shuru [\n    adad x = 5\n]\n")

    assert payload["ok"] is False
    assert payload["stage"] == "parser"
    assert payload["ast"] is None
    assert payload["symbolTable"] is None
    assert payload["tac"] is None

    lexemes = [token["lexeme"] for token in payload["tokens"]]
    assert lexemes[0] == "shuru"
    assert payload["tokens"][-1]["type"] == "EOF"

    error = payload["errors"][0]
    assert error["kind"] == "ParseError"
    assert error["line"] and error["column"]


# ---------------------------------------------------------------------------
# Semantic errors
# ---------------------------------------------------------------------------
def test_semantic_errors_keep_tokens_ast_and_symbol_table_but_no_tac():
    source = """\
shuru [
    adad a = "text"
    b = 1
    dikhao(c)
]
khatam
"""
    payload = compile_source(source, execute=True)

    assert payload["ok"] is False
    assert payload["stage"] == "semantic"
    assert payload["tokens"]
    assert payload["ast"]["node"] == "Program"
    assert payload["symbolTable"]["scopes"]
    assert payload["tac"] is None
    assert payload["execution"] is None


def test_all_semantic_errors_are_preserved_with_positions():
    source = """\
shuru [
    adad a = "text"
    b = 1
    dikhao(c)
]
khatam
"""
    payload = compile_source(source)

    assert len(payload["errors"]) == 3
    for error in payload["errors"]:
        assert error["kind"] == "SemanticError"
        assert isinstance(error["line"], int)
        assert isinstance(error["column"], int)
        assert error["message"]


# ---------------------------------------------------------------------------
# Runtime errors
# ---------------------------------------------------------------------------
def test_runtime_error_keeps_every_upstream_artifact():
    payload = compile_source(RUNTIME_ERROR, execute=True)

    assert payload["ok"] is False
    assert payload["stage"] == "execution"
    assert payload["tokens"]
    assert payload["ast"]["node"] == "Program"
    assert payload["symbolTable"]["scopes"]
    assert payload["tac"]["main"]["instructions"]

    error = payload["errors"][0]
    assert error["kind"] == "RomanUrduRuntimeError"
    assert "division by zero" in error["message"]
    assert error["line"] and error["column"]


def test_runtime_error_reports_output_as_unavailable():
    payload = compile_source(RUNTIME_ERROR, execute=True)
    execution = payload["execution"]

    assert execution["output"] is None
    assert execution["steps"] is None
    assert execution["returnValue"] is None
    assert execution["returnType"] is None
    assert execution["partialOutputAvailable"] is False
    assert "not available" in execution["note"]


# ---------------------------------------------------------------------------
# Limits, independence and JSON readiness
# ---------------------------------------------------------------------------
def test_deeply_nested_program_is_reported_as_a_limit_error():
    depth = 5000
    source = (
        "shuru [\n"
        + "agar (1) [\n" * depth
        + "]\n" * depth
        + "]\nkhatam\n"
    )

    payload = compile_source(source)

    assert payload["ok"] is False
    assert payload["stage"] == "parser"
    assert payload["errors"][0]["kind"] == "RecursionError"
    assert payload["tokens"]
    assert payload["ast"] is None


def test_requests_are_independent():
    first = compile_source(VALID, execute=True)
    second = compile_source("shuru [\n]\nkhatam\n", execute=True)
    third = compile_source(RUNTIME_ERROR, execute=True)

    assert first["execution"]["output"] == "7\n"
    assert second["ok"] is True
    assert second["symbolTable"]["scopes"]
    assert third["execution"]["output"] is None
    assert first["ok"] is True


def test_response_is_json_serialisable():
    payload = compile_source(VALID, stdin="1", execute=True)
    encoded = json.dumps(payload)
    assert json.loads(encoded) == payload


def test_response_always_exposes_the_same_keys():
    expected = {
        "ok",
        "execute",
        "stage",
        "tokens",
        "ast",
        "symbolTable",
        "tac",
        "execution",
        "errors",
    }
    for source in (VALID, "shuru [\n]\nkhatam\n", "@", "shuru ["):
        assert set(compile_source(source).keys()) == expected


def test_stage_is_always_a_known_stage():
    sources = [VALID, "@", "shuru [", "shuru [\n]\nkhatam\n", RUNTIME_ERROR]
    for source in sources:
        payload = compile_source(source, execute=True)
        assert payload["stage"] in STAGES


def test_service_metadata():
    assert SERVICE_NAME == "Roman Urdu Compiler"
    assert STAGES == ("lexer", "parser", "semantic", "codegen", "execution")
    assert MAX_SOURCE_LENGTH > 0
