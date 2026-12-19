"""Phase 6 tests: non-invasive scope recording for the semantic analyzer.

These tests exercise the *actual* scopes created while
:class:`~roman_urdu.semantic.analyzer.SemanticAnalyzer` runs, recovered by
subclassing (``roman_urdu.api.symbols_view``). No Phase 1-5 module is
modified, so the recording must agree with the plain analyzer's output.
"""

from roman_urdu.api.symbols_view import (
    RecordingAnalyzer,
    RecordingSymbolTable,
    symbols_to_json,
)
from roman_urdu.lexer import Lexer
from roman_urdu.parser import Parser
from roman_urdu.semantic import SemanticAnalyzer

# All line numbers below refer to this program.
PROGRAM = """\
kaam adad jama(adad a, adad b) [
    wapas a + b
]

shuru [
    adad n = jama(3, 4)
    agar (n > 5) [
        adad bara = n
        agar (n > 10) [
            adad bohat_bara = n
        ]
    ]
    warna [
        adad chota = n
    ]
    adad i = 0
    dohrao (i < 3) [
        adad andar = i
        i = i + 1
    ]
    ginti (adad k = 0; k < 2; k = k + 1) [
        adad l = k
    ]
]
khatam
"""

# (label, kind) in creation order - the exact set of lexical scopes.
EXPECTED_SCOPES = [
    ("global", "global"),
    ("function jama(adad a, adad b)", "function"),
    ("function jama body", "function-body"),
    ("main", "main"),
    ("agar @L7", "branch"),
    ("agar @L9", "branch"),
    ("warna @L13", "branch"),
    ("dohrao @L17", "loop-body"),
    ("ginti", "loop"),
    ("ginti body @L21", "loop-body"),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def analyze(source: str):
    """Parse *source* and record the scopes created during analysis."""
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    analyzer = RecordingAnalyzer()
    result = analyzer.analyze(program)
    return analyzer, result


def by_label(table: RecordingSymbolTable, label: str):
    for record in table.records:
        if record.label == label:
            return record
    raise AssertionError(f"no scope labelled {label!r}")


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------
def test_records_are_a_recording_symbol_table():
    analyzer, _ = analyze(PROGRAM)
    assert isinstance(analyzer.symbols, RecordingSymbolTable)


def test_scope_labels_and_kinds_in_creation_order():
    analyzer, _ = analyze(PROGRAM)
    actual = [(record.label, record.kind) for record in analyzer.symbols.records]
    assert actual == EXPECTED_SCOPES


def test_scope_ids_are_unique_and_sequential():
    analyzer, _ = analyze(PROGRAM)
    ids = [record.id for record in analyzer.symbols.records]
    assert ids == list(range(len(ids)))
    assert len(set(ids)) == len(ids)


def test_every_parent_references_an_existing_earlier_scope():
    analyzer, _ = analyze(PROGRAM)
    known = set()
    for record in analyzer.symbols.records:
        if record.parent_id is not None:
            assert record.parent_id in known
            assert record.parent_id < record.id
        known.add(record.id)


def test_root_scope_has_no_parent_and_no_variables():
    analyzer, _ = analyze(PROGRAM)
    root = analyzer.symbols.records[0]
    assert (root.id, root.label, root.kind) == (0, "global", "global")
    assert root.parent_id is None
    assert root.variables == []


# ---------------------------------------------------------------------------
# Nesting
# ---------------------------------------------------------------------------
def test_function_scope_is_the_child_of_the_root():
    analyzer, _ = analyze(PROGRAM)
    function_scope = by_label(analyzer.symbols, "function jama(adad a, adad b)")
    assert function_scope.kind == "function"
    assert function_scope.parent_id == 0
    assert (function_scope.line, function_scope.column) == (1, 1)


def test_function_body_scope_is_the_child_of_the_parameter_scope():
    analyzer, _ = analyze(PROGRAM)
    params = by_label(analyzer.symbols, "function jama(adad a, adad b)")
    body = by_label(analyzer.symbols, "function jama body")
    assert body.kind == "function-body"
    assert body.parent_id == params.id
    assert body.variables == []


def test_parameters_are_recorded_in_the_function_scope():
    analyzer, _ = analyze(PROGRAM)
    params = by_label(analyzer.symbols, "function jama(adad a, adad b)")
    assert [(v.name, v.type, v.kind) for v in params.variables] == [
        ("a", "adad", "parameter"),
        ("b", "adad", "parameter"),
    ]


def test_main_scope_holds_the_top_level_variables():
    analyzer, _ = analyze(PROGRAM)
    main = by_label(analyzer.symbols, "main")
    assert main.parent_id == 0
    assert [(v.name, v.type, v.kind) for v in main.variables] == [
        ("n", "adad", "variable"),
        ("i", "adad", "variable"),
    ]


def test_nested_if_scopes_are_children_of_their_enclosing_block():
    analyzer, _ = analyze(PROGRAM)
    main = by_label(analyzer.symbols, "main")
    outer_if = by_label(analyzer.symbols, "agar @L7")
    inner_if = by_label(analyzer.symbols, "agar @L9")
    else_block = by_label(analyzer.symbols, "warna @L13")

    assert outer_if.parent_id == main.id
    assert inner_if.parent_id == outer_if.id
    assert else_block.parent_id == main.id

    assert [v.name for v in outer_if.variables] == ["bara"]
    assert [v.name for v in inner_if.variables] == ["bohat_bara"]
    assert [v.name for v in else_block.variables] == ["chota"]


def test_while_body_is_its_own_scope_under_main():
    analyzer, _ = analyze(PROGRAM)
    main = by_label(analyzer.symbols, "main")
    loop_body = by_label(analyzer.symbols, "dohrao @L17")
    assert loop_body.kind == "loop-body"
    assert loop_body.parent_id == main.id
    assert [v.name for v in loop_body.variables] == ["andar"]


def test_ginti_has_a_dedicated_loop_scope_then_a_body_scope():
    analyzer, _ = analyze(PROGRAM)
    main = by_label(analyzer.symbols, "main")
    loop = by_label(analyzer.symbols, "ginti")
    body = by_label(analyzer.symbols, "ginti body @L21")

    assert loop.kind == "loop"
    assert loop.parent_id == main.id
    # The initializer declaration belongs to the loop scope, not to main.
    assert [v.name for v in loop.variables] == ["k"]

    assert body.kind == "loop-body"
    assert body.parent_id == loop.id
    assert [v.name for v in body.variables] == ["l"]


def test_shadowed_variables_live_in_different_scopes():
    source = """\
shuru [
    adad x = 1
    agar (x > 0) [
        adad x = 2
    ]
]
khatam
"""
    analyzer, result = analyze(source)
    assert result.ok

    main = by_label(analyzer.symbols, "main")
    branch = by_label(analyzer.symbols, "agar @L3")
    assert [v.name for v in main.variables] == ["x"]
    assert [v.name for v in branch.variables] == ["x"]
    assert main.id != branch.id


def test_deeply_nested_blocks_all_get_distinct_scopes():
    source = """\
shuru [
    agar (1) [
        agar (1) [
            agar (1) [
                agar (1) [
                    adad gahra = 1
                ]
            ]
        ]
    ]
]
khatam
"""
    analyzer, result = analyze(source)
    assert result.ok

    records = analyzer.symbols.records
    assert len(records) == 6  # global + main + four nested blocks
    parents = [record.parent_id for record in records]
    assert parents == [None, 0, 1, 2, 3, 4]

    innermost = records[-1]
    assert [v.name for v in innermost.variables] == ["gahra"]


# ---------------------------------------------------------------------------
# Equivalence with the unmodified analyzer
# ---------------------------------------------------------------------------
def _plain_result(source: str):
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    return SemanticAnalyzer().analyze(program)


def test_recording_analyzer_agrees_on_a_valid_program():
    _, recorded = analyze(PROGRAM)
    plain = _plain_result(PROGRAM)

    assert recorded.ok and plain.ok
    assert recorded.errors == plain.errors
    assert recorded.functions == plain.functions


def test_recording_analyzer_agrees_on_an_invalid_program():
    source = """\
shuru [
    adad x = "jumla"
    dikhao(ghair_maujood)
    y = 5
]
khatam
"""
    analyzer, recorded = analyze(source)
    plain = _plain_result(source)

    assert not recorded.ok
    assert len(recorded.errors) >= 3
    assert [error.message for error in recorded.errors] == [
        error.message for error in plain.errors
    ]
    assert [error.line for error in recorded.errors] == [
        error.line for error in plain.errors
    ]
    assert recorded.functions == plain.functions
    # Recording still captured the scopes that were opened before failing.
    assert [record.label for record in analyzer.symbols.records] == [
        "global",
        "main",
    ]


# ---------------------------------------------------------------------------
# JSON shape
# ---------------------------------------------------------------------------
def test_symbols_to_json_shape():
    analyzer, result = analyze(PROGRAM)
    payload = symbols_to_json(analyzer.symbols, result.functions)

    assert [scope["label"] for scope in payload["scopes"]] == [
        label for label, _kind in EXPECTED_SCOPES
    ]
    assert [scope["kind"] for scope in payload["scopes"]] == [
        kind for _label, kind in EXPECTED_SCOPES
    ]
    assert payload["scopes"][0]["parentId"] is None
    assert payload["scopes"][1]["parentId"] == 0

    assert payload["functions"] == [
        {
            "name": "jama",
            "returnType": "adad",
            "arity": 2,
            "params": [
                {"name": "a", "type": "adad"},
                {"name": "b", "type": "adad"},
            ],
            "line": 1,
            "column": 1,
        }
    ]


def test_symbols_to_json_is_deterministic():
    analyzer, result = analyze(PROGRAM)
    first = symbols_to_json(analyzer.symbols, result.functions)
    second = symbols_to_json(analyzer.symbols, result.functions)
    assert first == second
