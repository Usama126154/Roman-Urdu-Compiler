"""JSON serialisers for the Roman Urdu compiler artifacts (Phase 6).

Every serialiser returns plain ``dict``/``list``/scalar structures that
:mod:`json` can encode directly. Original enum and AST node names are always
preserved (for example ``"type": "KW_SHURU"``, ``"node": "VarDecl"``); any
design-friendly renaming happens in the frontend.
"""

from __future__ import annotations

from dataclasses import fields, is_dataclass
from typing import Any, Dict, List, Optional

from ..ast import nodes as ast
from ..errors.errors import RomanUrduError
from ..interpreter.executor import ExecutionResult
from ..ir.instructions import (
    Const,
    FunctionRef,
    Instruction,
    Label,
    TACFunction,
    TACProgram,
    Temp,
    TypeRef,
    Var,
)
from ..lexer.token import Token

__all__ = [
    "token_to_json",
    "tokens_to_json",
    "ast_to_json",
    "tac_to_json",
    "execution_to_json",
    "error_to_json",
]


# ---------------------------------------------------------------------------
# Lexical
# ---------------------------------------------------------------------------
def token_to_json(token: Token) -> Dict[str, Any]:
    """Serialise one token. ``literal`` is left as ``int``/``str``/``None``."""
    return {
        "type": token.type.name,
        "lexeme": token.lexeme,
        "literal": token.literal,
        "line": token.line,
        "column": token.column,
    }


def tokens_to_json(tokens: List[Token]) -> List[Dict[str, Any]]:
    return [token_to_json(token) for token in tokens]


# ---------------------------------------------------------------------------
# AST
# ---------------------------------------------------------------------------
def _value_to_json(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, ast.Node):
        return ast_to_json(value)
    if isinstance(value, (list, tuple)):
        return [_value_to_json(item) for item in value]
    return repr(value)


def ast_to_json(node: Optional[ast.Node]) -> Optional[Dict[str, Any]]:
    """Serialise any AST node generically.

    The node's class name is reported as ``"node"`` and every dataclass field
    becomes a property; ``line``/``column`` are reported only once.
    """
    if node is None:
        return None
    if not is_dataclass(node):
        return {"node": type(node).__name__, "value": repr(node)}

    data: Dict[str, Any] = {
        "node": type(node).__name__,
        "line": getattr(node, "line", None),
        "column": getattr(node, "column", None),
    }
    for field_info in fields(node):
        if field_info.name in ("line", "column"):
            continue
        data[field_info.name] = _value_to_json(getattr(node, field_info.name))
    return data


# ---------------------------------------------------------------------------
# Three-address code
# ---------------------------------------------------------------------------
def _operand_to_json(operand: Any) -> Optional[Dict[str, Any]]:
    if operand is None:
        return None
    if isinstance(operand, Const):
        value = operand.value
        text = f'"{value}"' if isinstance(value, str) else str(value)
        return {"kind": "const", "name": None, "value": value, "text": text}
    if isinstance(operand, Var):
        operand_kind = "var"
    elif isinstance(operand, Temp):
        operand_kind = "temp"
    elif isinstance(operand, Label):
        operand_kind = "label"
    elif isinstance(operand, FunctionRef):
        operand_kind = "function"
    elif isinstance(operand, TypeRef):
        operand_kind = "type"
    else:
        operand_kind = "unknown"
    return {
        "kind": operand_kind,
        "name": getattr(operand, "name", None),
        "value": None,
        "text": getattr(operand, "name", ""),
    }


def _instruction_to_json(index: int, instruction: Instruction) -> Dict[str, Any]:
    return {
        "index": index,
        "opcode": instruction.op.name,
        "op": instruction.op.value,
        "dest": _operand_to_json(instruction.dest),
        "arg1": _operand_to_json(instruction.arg1),
        "arg2": _operand_to_json(instruction.arg2),
        "line": instruction.line,
        "column": instruction.column,
        "text": str(instruction),
    }


def _tac_function_to_json(function: TACFunction) -> Dict[str, Any]:
    instructions = [
        _instruction_to_json(index, instruction)
        for index, instruction in enumerate(function.instructions)
    ]
    return {
        "name": function.name,
        "returnType": function.return_type,
        "params": [param.name for param in function.params],
        "instructions": instructions,
        "text": "\n".join(entry["text"] for entry in instructions),
    }


def tac_to_json(program: TACProgram) -> Dict[str, Any]:
    return {
        "main": _tac_function_to_json(program.main),
        "functions": {
            name: _tac_function_to_json(function)
            for name, function in program.functions.items()
        },
    }


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------
def execution_to_json(result: ExecutionResult) -> Dict[str, Any]:
    return {
        "output": result.output,
        "steps": result.steps,
        "returnValue": result.return_value,
        "returnType": result.return_type,
        "partialOutputAvailable": True,
        "note": None,
    }


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
def error_to_json(error: BaseException) -> Dict[str, Any]:
    """Serialise a compiler error, preserving its message, line and column."""
    return {
        "kind": getattr(error, "kind", type(error).__name__),
        "message": getattr(error, "message", str(error)),
        "line": getattr(error, "line", None),
        "column": getattr(error, "column", None),
        "isCompilerError": isinstance(error, RomanUrduError),
    }
