"""Roman Urdu language specification - keyword table.

This module is the SINGLE SOURCE OF TRUTH for the language keywords.
All keywords are case-sensitive and must not be renamed or extended
without an approved change to the project proposal.

Code blocks in the language are delimited by square brackets: [ ... ]
"""

# ---------------------------------------------------------------------------
# Type keywords
# ---------------------------------------------------------------------------
TYPE_ADAD = "adad"    # integer
TYPE_JUMLA = "jumla"  # string
TYPE_HARF = "harf"    # character
TYPE_KHALI = "khali"  # void

# ---------------------------------------------------------------------------
# Control-flow keywords
# ---------------------------------------------------------------------------
KW_AGAR = "agar"              # if
KW_WARNA_AGAR = "warna_agar"  # else if
KW_WARNA = "warna"            # else
KW_DOHRAO = "dohrao"          # while
KW_GINTI = "ginti"            # for

# ---------------------------------------------------------------------------
# Input / output keywords
# ---------------------------------------------------------------------------
KW_LO = "lo"          # input
KW_DIKHAO = "dikhao"  # print

# ---------------------------------------------------------------------------
# Function keywords
# ---------------------------------------------------------------------------
KW_KAAM = "kaam"    # function
KW_WAPAS = "wapas"  # return

# ---------------------------------------------------------------------------
# Program delimiters
# ---------------------------------------------------------------------------
KW_SHURU = "shuru"  # program start
KW_KHATAM = "khatam"  # program end

# ---------------------------------------------------------------------------
# Logical operators
# ---------------------------------------------------------------------------
OP_AUR = "aur"    # logical AND
OP_YA = "ya"      # logical OR
OP_NAHI = "nahi"  # logical NOT

# ---------------------------------------------------------------------------
# Grouped views (convenient for the later lexer stage)
# ---------------------------------------------------------------------------
TYPE_KEYWORDS = frozenset({TYPE_ADAD, TYPE_JUMLA, TYPE_HARF, TYPE_KHALI})

CONTROL_KEYWORDS = frozenset(
    {KW_AGAR, KW_WARNA_AGAR, KW_WARNA, KW_DOHRAO, KW_GINTI}
)

IO_KEYWORDS = frozenset({KW_LO, KW_DIKHAO})

FUNCTION_KEYWORDS = frozenset({KW_KAAM, KW_WAPAS})

DELIMITER_KEYWORDS = frozenset({KW_SHURU, KW_KHATAM})

LOGICAL_OPERATORS = frozenset({OP_AUR, OP_YA, OP_NAHI})

ALL_KEYWORDS = (
    TYPE_KEYWORDS
    | CONTROL_KEYWORDS
    | IO_KEYWORDS
    | FUNCTION_KEYWORDS
    | DELIMITER_KEYWORDS
    | LOGICAL_OPERATORS
)

# Human-readable reference (Roman Urdu -> meaning)
KEYWORD_REFERENCE = {
    TYPE_ADAD: "integer",
    TYPE_JUMLA: "string",
    TYPE_HARF: "character",
    TYPE_KHALI: "void",
    KW_AGAR: "if",
    KW_WARNA_AGAR: "else if",
    KW_WARNA: "else",
    KW_DOHRAO: "while",
    KW_GINTI: "for",
    KW_LO: "input",
    KW_DIKHAO: "print",
    KW_KAAM: "function",
    KW_WAPAS: "return",
    KW_SHURU: "program start",
    KW_KHATAM: "program end",
    OP_AUR: "logical AND",
    OP_YA: "logical OR",
    OP_NAHI: "logical NOT",
}

# Delimiters used by the language
BLOCK_OPEN = "["
BLOCK_CLOSE = "]"
