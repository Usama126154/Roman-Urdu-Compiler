# Roman Urdu Compiler

A compiler for a custom programming language that uses **Roman Urdu** keywords.
Built with a **Python** compiler backend and a **React + Vite** frontend.

> Status: **Skeleton / Phase 0** — project structure and tooling only.
> No compiler logic or UI has been implemented yet.

---

## Language Specification

The language uses the following **exact, case-sensitive** Roman Urdu keywords.
Code blocks are delimited with square brackets `[ ]`.

| Keyword | Meaning | Category |
|---|---|---|
| `adad` | integer | type |
| `jumla` | string | type |
| `harf` | character | type |
| `khali` | void | type |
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
| `aur` | logical AND | operator |
| `ya` | logical OR | operator |
| `nahi` | logical NOT | operator |

The keyword table is defined once in
[backend/src/roman_urdu/keywords.py](backend/src/roman_urdu/keywords.py) and is
the single source of truth for the language.

**Execution model:** direct interpretation
(lexer → parser → AST → TAC → tree-walking interpreter).

---

## Project Structure

```text
Roman_Urdu/
├─ .gitignore
├─ README.md
├─ backend/                          # Python compiler backend
│  ├─ pyproject.toml
│  ├─ requirements.txt
│  └─ src/roman_urdu/
│     ├─ keywords.py                # language keyword specification
│     ├─ lexer/                     # tokenizer
│     ├─ parser/                    # syntax analysis
│     ├─ ast/                       # AST node definitions
│     ├─ semantic/                  # semantic analysis
│     ├─ ir/                        # three-address code (TAC)
│     ├─ interpreter/              # execution engine
│     └─ errors/                    # error types
└─ frontend/                         # React + Vite + TypeScript app
```

---

## Prerequisites

- Python >= 3.11
- Node.js >= 18 and npm
- Git

---

## Setup

### Backend

```powershell
# create the virtual environment
python -m venv backend/.venv

# activate it (PowerShell)
backend\.venv\Scripts\Activate.ps1

# install dependencies
pip install -r backend/requirements.txt
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

---

## License

MIT
