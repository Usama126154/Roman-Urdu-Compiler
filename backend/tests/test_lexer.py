"""Unit tests for successful tokenization by the Roman Urdu lexer."""

import pytest

from roman_urdu.lexer import Lexer, TokenType

TT = TokenType

KEYWORDS = {
    "adad": TT.KW_ADAD,
    "jumla": TT.KW_JUMLA,
    "harf": TT.KW_HARF,
    "khali": TT.KW_KHALI,
    "agar": TT.KW_AGAR,
    "warna_agar": TT.KW_WARNA_AGAR,
    "warna": TT.KW_WARNA,
    "dohrao": TT.KW_DOHRAO,
    "ginti": TT.KW_GINTI,
    "lo": TT.KW_LO,
    "dikhao": TT.KW_DIKHAO,
    "kaam": TT.KW_KAAM,
    "wapas": TT.KW_WAPAS,
    "shuru": TT.KW_SHURU,
    "khatam": TT.KW_KHATAM,
    "aur": TT.KW_AUR,
    "ya": TT.KW_YA,
    "nahi": TT.KW_NAHI,
}


def lex(source):
    return Lexer(source).tokenize()


def types(source):
    return [t.type for t in lex(source)]


# ---------------------------------------------------------------------------
# Keywords
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("word,expected", sorted(KEYWORDS.items()))
def test_keyword_recognition(word, expected):
    tokens = lex(word)
    assert tokens[0].type is expected
    assert tokens[0].lexeme == word
    assert tokens[1].type is TT.EOF


def test_all_18_keywords_covered():
    assert len(KEYWORDS) == 18


@pytest.mark.parametrize(
    "word", ["Adad", "ADAD", "Agar", "AGAR", "Dikhao", "SHURU", "Nahi"]
)
def test_keywords_are_case_sensitive(word):
    tokens = lex(word)
    assert tokens[0].type is TT.IDENTIFIER
    assert tokens[0].lexeme == word


# ---------------------------------------------------------------------------
# Identifiers
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("src", ["x", "_temp", "count1", "a_b_c", "_", "Warna"])
def test_identifiers(src):
    tokens = lex(src)
    assert tokens[0].type is TT.IDENTIFIER
    assert tokens[0].lexeme == src
    assert tokens[1].type is TT.EOF


def test_identifier_cannot_start_with_digit():
    tokens = lex("2x")
    assert tokens[0].type is TT.INT and tokens[0].lexeme == "2"
    assert tokens[1].type is TT.IDENTIFIER and tokens[1].lexeme == "x"


def test_keyword_prefixed_word_is_identifier():
    # "warna_agar" is a keyword, but "warna_agarx" is a single identifier.
    tokens = lex("warna_agarx")
    assert tokens[0].type is TT.IDENTIFIER
    assert tokens[0].lexeme == "warna_agarx"


# ---------------------------------------------------------------------------
# Integers
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("src,value", [("0", 0), ("7", 7), ("007", 7), ("12345", 12345)])
def test_integer_literals(src, value):
    tokens = lex(src)
    assert tokens[0].type is TT.INT
    assert tokens[0].literal == value
    assert tokens[1].type is TT.EOF


# ---------------------------------------------------------------------------
# Strings and characters
# ---------------------------------------------------------------------------
def test_string_literal():
    tokens = lex('"Ali"')
    assert tokens[0].type is TT.STRING
    assert tokens[0].literal == "Ali"


def test_empty_string_literal():
    tokens = lex('""')
    assert tokens[0].type is TT.STRING
    assert tokens[0].literal == ""


def test_char_literal():
    tokens = lex("'A'")
    assert tokens[0].type is TT.CHAR
    assert tokens[0].literal == "A"


def test_char_literal_space():
    tokens = lex("' '")
    assert tokens[0].type is TT.CHAR
    assert tokens[0].literal == " "


# ---------------------------------------------------------------------------
# Operators and punctuation
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "src,expected",
    [
        ("+", TT.PLUS),
        ("-", TT.MINUS),
        ("*", TT.STAR),
        ("/", TT.SLASH),
        ("%", TT.PERCENT),
        ("=", TT.ASSIGN),
        ("==", TT.EQ),
        ("!=", TT.NEQ),
        ("<", TT.LT),
        (">", TT.GT),
        ("<=", TT.LTE),
        (">=", TT.GTE),
    ],
)
def test_operators(src, expected):
    tokens = lex(src)
    assert tokens[0].type is expected
    assert tokens[0].lexeme == src
    assert tokens[1].type is TT.EOF


@pytest.mark.parametrize(
    "src,expected",
    [
        ("[", TT.LBRACKET),
        ("]", TT.RBRACKET),
        ("(", TT.LPAREN),
        (")", TT.RPAREN),
        (",", TT.COMMA),
        (";", TT.SEMICOLON),
    ],
)
def test_punctuation(src, expected):
    tokens = lex(src)
    assert tokens[0].type is expected
    assert tokens[1].type is TT.EOF


def test_maximal_munch_equals_vs_assign():
    assert types("a == b") == [TT.IDENTIFIER, TT.EQ, TT.IDENTIFIER, TT.EOF]
    assert types("a = b") == [TT.IDENTIFIER, TT.ASSIGN, TT.IDENTIFIER, TT.EOF]


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------
def test_line_comment_skipped():
    assert types("// comment\nadad") == [TT.KW_ADAD, TT.EOF]


def test_line_comment_at_eof():
    assert types("adad // trailing comment") == [TT.KW_ADAD, TT.EOF]


def test_block_comment_skipped():
    assert types("/* a\n multi-line */ adad") == [TT.KW_ADAD, TT.EOF]


def test_slash_is_still_division():
    assert types("a / b") == [TT.IDENTIFIER, TT.SLASH, TT.IDENTIFIER, TT.EOF]


# ---------------------------------------------------------------------------
# Position tracking and whitespace handling
# ---------------------------------------------------------------------------
def test_line_and_column_tracking():
    tokens = lex("adad x = 5\n x = x + 1")
    second_line = [t for t in tokens if t.line == 2]
    assert second_line[0].lexeme == "x"
    assert second_line[0].column == 2


def test_crlf_counts_as_single_newline():
    tokens = lex("adad\r\njumla")
    assert tokens[0].line == 1
    assert tokens[1].lexeme == "jumla"
    assert tokens[1].line == 2


def test_bom_is_ignored():
    tokens = lex("\ufeffadad")
    assert tokens[0].type is TT.KW_ADAD
    assert tokens[0].line == 1
    assert tokens[0].column == 1


def test_only_eof_for_empty_source():
    assert types("") == [TT.EOF]


def test_only_eof_for_whitespace():
    assert types("   \n\t  ") == [TT.EOF]


# ---------------------------------------------------------------------------
# Full program
# ---------------------------------------------------------------------------
def test_full_program_tokenization():
    source = (
        "kaam adad jama(adad a, adad b) [\n"
        "    wapas a + b\n"
        "]\n"
        "shuru [\n"
        "    adad nateeja = jama(3, 4)\n"
        "    dikhao(nateeja)\n"
        "]\n"
        "khatam"
    )
    tokens = lex(source)
    assert tokens[0].type is TT.KW_KAAM
    assert tokens[-1].type is TT.EOF
    assert types(source)[:6] == [
        TT.KW_KAAM,
        TT.KW_ADAD,
        TT.IDENTIFIER,
        TT.LPAREN,
        TT.KW_ADAD,
        TT.IDENTIFIER,
    ]
