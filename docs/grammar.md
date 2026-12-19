# Roman Urdu Compiler — Language Grammar & Specification

> Source: the authoritative university project proposal for the **Roman Urdu Compiler**.
> This document records the language rules exactly as specified. No rules are invented or modified here.

Roman Urdu Compiler is a compiler for a custom programming language that uses Roman Urdu
keywords. Code blocks are delimited with square brackets `[ ]`.

---

## 1. Program Structure

There is exactly **one** main program:

```text
shuru [ statements ] khatam
```

Rules:

- The main program starts with `shuru` and ends with `khatam`.
- **Function definitions must appear before `shuru`.**
- **Nothing is allowed after `khatam`.**

---

## 2. Keywords

The language uses the following keywords:

```text
adad, jumla, harf, khali, agar, warna_agar, warna, dohrao, ginti,
lo, dikhao, kaam, wapas, shuru, khatam, aur, ya, nahi
```

- **All keywords are case-sensitive.**

| Keyword | Meaning | Category |
|---|---|---|
| `adad` | integer | type |
| `jumla` | string | type |
| `harf` | character | type |
| `khali` | void | type / return type |
| `agar` | if | control |
| `warna_agar` | else if | control |
| `warna` | else | control |
| `dohrao` | while | control |
| `ginti` | for | control |
| `lo` | input | I/O |
| `dikhao` | print | I/O |
| `kaam` | function | function |
| `wapas` | return | function |
| `shuru` | program start | delimiter |
| `khatam` | program end | delimiter |
| `aur` | logical AND | logical operator |
| `ya` | logical OR | logical operator |
| `nahi` | logical NOT | logical operator |

---

## 3. Data Types

| Type | Description |
|---|---|
| `adad` | integer |
| `jumla` | string, using **double quotes** |
| `harf` | single character, using **single quotes** |
| `khali` | void return type |

Additional rules:

- **There is no separate boolean type.**
- Conditions evaluate internally to **`1`** or **`0`**.

---

## 4. Variables and Scope

- **Declaration:** `datatype identifier = expression`
- **Assignment:** `identifier = expression`
- Variables **must be declared and initialized before use.**
- **No redeclaration** in the same scope.
- **Every square-bracket block creates a new scope.**
- Inner scopes **may shadow** outer variables.
- **No global variables.**
- **Function parameters are local.**

Examples:

```text
adad x = 5
jumla naam = "Ali"
harf c = 'A'
x = x + 1
```

---

## 5. Operators and Precedence

**Arithmetic:** `+`, `-`, `*`, `/`, `%`

**Comparison:** `==`, `!=`, `<`, `>`, `<=`, `>=`

**Logical:** `aur`, `ya`, `nahi`

**Precedence (highest to lowest):**

1. `nahi` and unary `-`
2. `*`, `/`, `%`
3. `+`, `-`
4. `<`, `>`, `<=`, `>=`
5. `==`, `!=`
6. `aur`
7. `ya`

Additional rule:

- **Division is integer division.**

---

## 6. Input and Output

- `lo("prompt")` reads input and converts it according to the declared variable type.
- `dikhao(expression)` prints the expression followed by a newline.
- **Invalid integer input produces a runtime error.**

Examples:

```text
adad umar = lo("Apni umar likhein: ")
dikhao(umar)
```

---

## 7. Control Flow

All code blocks use square brackets `[ ]`.

### 7.1 `agar` / `warna_agar` / `warna`

```text
agar (x > 5) [
    dikhao("bara")
]
warna_agar (x == 5) [
    dikhao("barabar")
]
warna [
    dikhao("chota")
]
```

### 7.2 `dohrao` (while)

```text
adad i = 1
dohrao (i <= 5) [
    dikhao(i)
    i = i + 1
]
```

### 7.3 `ginti` (for)

The three sections inside `ginti ( … )` are separated by `;`:
an initializer (declaration **or** assignment), a condition, and an update assignment.

```text
ginti (adad i = 0; i < 5; i = i + 1) [
    dikhao(i)
]
```

---

## 8. Functions

Syntax:

```text
kaam returnType functionName(parameters) [ statements ]
```

Rules:

- **Supported return types:** `adad`, `jumla`, `harf`, `khali`.
- **Non-`khali` functions must return the correct type on every path.**
- **Function arguments are passed by value.**
- **Functions must be defined before `shuru`.**
- **Only previously defined functions and self-recursion are allowed.**

Example:

```text
kaam adad jama(adad a, adad b) [
    wapas a + b
]

shuru [
    adad nateeja = jama(3, 4)
    dikhao(nateeja)
]
khatam
```

---

## 9. Comments

- `//` — single-line comment
- `/* */` — multi-line comment

Examples:

```text
// yeh single-line comment hai

/*
   yeh
   multi-line
   comment hai
*/
```

---

## 10. Formal Grammar (EBNF)

```ebnf
program    = { function }, "shuru", "[", { statement }, "]", "khatam" ;

function   = "kaam", rettype, ID, "(", [ params ], ")", block ;

rettype    = "adad" | "jumla" | "harf" | "khali" ;

params     = type, ID, { ",", type, ID } ;

type       = "adad" | "jumla" | "harf" ;

block      = "[", { statement }, "]" ;

statement  = declaration | assignment | output | if_stmt | while_stmt
           | for_stmt | return_stmt | call_stmt ;

declaration = type, ID, "=", expr ;
assignment  = ID, "=", expr ;
output      = "dikhao", "(", expr, ")" ;
call_stmt   = ID, "(", [ args ], ")" ;
return_stmt = "wapas", [ expr ] ;

if_stmt     = "agar", "(", expr, ")", block,
              { "warna_agar", "(", expr, ")", block },
              [ "warna", block ] ;

while_stmt  = "dohrao", "(", expr, ")", block ;

for_stmt    = "ginti", "(", ( declaration | assignment ), ";", expr, ";",
              assignment, ")", block ;

expr        = or_expr ;
or_expr     = and_expr, { "ya", and_expr } ;
and_expr    = eq_expr, { "aur", eq_expr } ;
eq_expr     = rel_expr, { ( "==" | "!=" ), rel_expr } ;
rel_expr    = add_expr, { ( "<" | ">" | "<=" | ">=" ), add_expr } ;
add_expr    = mul_expr, { ( "+" | "-" ), mul_expr } ;
mul_expr    = unary, { ( "*" | "/" | "%" ), unary } ;
unary       = ( "nahi" | "-" ), unary | primary ;
primary     = INT | STRING | CHAR | ID | call | input | "(", expr, ")" ;
call        = ID, "(", [ args ], ")" ;
input       = "lo", "(", STRING, ")" ;
args        = expr, { ",", expr } ;
```

---

## Restrictions (for this documentation phase)

- No lexer or parser is implemented.
- `keywords.py` is not changed.
- `README`, `pyproject.toml` and the frontend are not modified.
- No dependencies are installed.
- Nothing is deleted or overwritten.
