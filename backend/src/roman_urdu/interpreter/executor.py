"""Iterative three-address-code (TAC) interpreter for the Roman Urdu compiler.

Executes the flat IR produced by :mod:`roman_urdu.ir.generator` with an explicit
program counter and a stack of call frames. The interpreter is **iterative**
(no Python recursion), so deep and self-recursive Roman Urdu calls are bounded
only by ``max_depth``.

Runtime model
-------------
* Every invocation gets an independent :class:`_Frame` with its own ``locals``
  dictionary. IR variable/temporary names are program-global but reused per
  call, so storage must be per frame.
* Arguments flow through a value stack: ``PARAM`` pushes, ``CALL`` pops
  ``argc`` values. This preserves the left-to-right order for nested calls and
  multiple arguments.
* Runtime values are plain Python objects: ``int`` for ``adad`` and ``str`` for
  ``jumla``/``harf``. Everything that requires type knowledge (ADD vs CONCAT,
  comparison opcodes, declared types) was decided at compile time, so the
  runtime performs no type inference.

Errors are raised as :class:`RomanUrduRuntimeError`, always carrying the
originating instruction's ``line``/``column``.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Union

from .. import keywords as kw
from ..ast import nodes as ast
from ..errors.errors import RomanUrduRuntimeError
from ..ir.generator import generate
from ..ir.instructions import (
    Const,
    Instruction,
    Opcode,
    TACFunction,
    TACProgram,
    Temp,
    Var,
)
from ..parser import parse
from ..semantic import analyze

__all__ = [
    "Interpreter",
    "ExecutionResult",
    "SemanticAnalysisError",
    "interpret",
    "run",
]

_T_ADAD = kw.TYPE_ADAD
_T_JUMLA = kw.TYPE_JUMLA
_T_HARF = kw.TYPE_HARF
_T_KHALI = kw.TYPE_KHALI

# A destination operand is always a variable or a temporary.
Dest = Union[Var, Temp]

# Input may be an iterable of lines, a ``prompt -> line`` callable, or ``None``
# for interactive console input.
InputSource = Union[Iterable[str], Callable[[str], str], None]

_DEFAULT_MAX_STEPS = 1_000_000
_DEFAULT_MAX_DEPTH = 1000


class SemanticAnalysisError(Exception):
    """Raised by :func:`run` when semantic analysis finds one or more errors.

    The **complete** list of :class:`~roman_urdu.errors.errors.SemanticError`
    objects is exposed on :attr:`errors`.
    """

    def __init__(self, errors: List[object]) -> None:
        self.errors = list(errors)
        super().__init__(
            f"semantic analysis failed with {len(self.errors)} error(s)"
        )


@dataclass
class ExecutionResult:
    """Outcome of an execution run."""

    output: str = ""
    steps: int = 0
    return_value: object = None
    return_type: str = _T_KHALI


@dataclass
class _Frame:
    """One activation record on the call stack."""

    function: TACFunction
    labels: Dict[str, int]
    pending_dest: Optional[Dest] = None
    locals: Dict[str, object] = field(default_factory=dict)
    pc: int = 0


class Interpreter:
    """Executes a :class:`TACProgram`."""

    def __init__(
        self,
        input_source: InputSource = None,
        *,
        max_steps: Optional[int] = _DEFAULT_MAX_STEPS,
        max_depth: int = _DEFAULT_MAX_DEPTH,
    ) -> None:
        self._input_source = input_source
        self.max_steps = max_steps
        self.max_depth = max_depth
        self._input_iter: Optional[Iterator[str]] = None
        self._arg_stack: List[object] = []
        self._output_parts: List[str] = []
        self._steps = 0
        self._return_value: object = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def interpret(self, program: TACProgram) -> ExecutionResult:
        self._reset()
        stack: List[_Frame] = [self._make_frame(program.main, None)]

        while stack:
            frame = stack[-1]
            instructions = frame.function.instructions
            if frame.pc >= len(instructions):
                self._handle_fall_through(frame, stack)
                continue

            instr = instructions[frame.pc]
            if self.max_steps is not None and self._steps >= self.max_steps:
                raise RomanUrduRuntimeError(
                    "execution step limit exceeded", instr.line, instr.column
                )
            frame.pc += 1
            self._steps += 1
            self._execute(instr, frame, stack, program)

        return ExecutionResult(
            output="".join(self._output_parts),
            steps=self._steps,
            return_value=self._return_value,
            return_type=program.main.return_type,
        )

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------
    def _reset(self) -> None:
        self._arg_stack = []
        self._output_parts = []
        self._steps = 0
        self._return_value = None
        if self._input_source is not None and not callable(self._input_source):
            self._input_iter = iter(self._input_source)

    @staticmethod
    def _make_frame(
        function: TACFunction, pending_dest: Optional[Dest]
    ) -> _Frame:
        labels = {
            instr.arg1.name: index
            for index, instr in enumerate(function.instructions)
            if instr.op is Opcode.LABEL
        }
        return _Frame(function=function, labels=labels, pending_dest=pending_dest)

    def _runtime_error(
        self, message: str, instr: Instruction
    ) -> RomanUrduRuntimeError:
        return RomanUrduRuntimeError(message, instr.line, instr.column)

    # ------------------------------------------------------------------
    # Operand access
    # ------------------------------------------------------------------
    def _read(
        self, operand: object, frame: _Frame, instr: Instruction
    ) -> object:
        if isinstance(operand, Const):
            return operand.value
        name = operand.name  # Var or Temp
        if name not in frame.locals:
            raise self._runtime_error(
                f"variable '{name}' used before assignment", instr
            )
        return frame.locals[name]

    @staticmethod
    def _text(value: object) -> str:
        return str(value)

    # ------------------------------------------------------------------
    # Frame lifecycle
    # ------------------------------------------------------------------
    def _pop_frame(
        self, frame: _Frame, value: object, stack: List[_Frame]
    ) -> None:
        stack.pop()
        if stack:
            dest = frame.pending_dest
            if dest is not None:
                stack[-1].locals[dest.name] = value
        else:
            self._return_value = value

    def _handle_fall_through(self, frame: _Frame, stack: List[_Frame]) -> None:
        """A frame reached the end of its instruction list without ``RETURN``."""
        if frame.function.return_type != _T_KHALI:
            instructions = frame.function.instructions
            last = instructions[-1] if instructions else None
            line = last.line if last is not None else 0
            column = last.column if last is not None else 0
            raise RomanUrduRuntimeError(
                f"function '{frame.function.name}' ended without returning a "
                f"value of type '{frame.function.return_type}'",
                line,
                column,
            )
        # ``khali`` functions implicitly return nothing.
        self._pop_frame(frame, None, stack)

    # ------------------------------------------------------------------
    # Instruction dispatch
    # ------------------------------------------------------------------
    def _execute(
        self,
        instr: Instruction,
        frame: _Frame,
        stack: List[_Frame],
        program: TACProgram,
    ) -> None:
        op = instr.op
        dest = instr.dest

        if op is Opcode.ASSIGN:
            frame.locals[dest.name] = self._read(instr.arg1, frame, instr)

        elif op is Opcode.ADD:
            frame.locals[dest.name] = (
                self._read(instr.arg1, frame, instr)
                + self._read(instr.arg2, frame, instr)
            )
        elif op is Opcode.SUB:
            frame.locals[dest.name] = (
                self._read(instr.arg1, frame, instr)
                - self._read(instr.arg2, frame, instr)
            )
        elif op is Opcode.MUL:
            frame.locals[dest.name] = (
                self._read(instr.arg1, frame, instr)
                * self._read(instr.arg2, frame, instr)
            )
        elif op is Opcode.DIV:
            left = self._read(instr.arg1, frame, instr)
            right = self._read(instr.arg2, frame, instr)
            if right == 0:
                raise self._runtime_error("division by zero", instr)
            frame.locals[dest.name] = self._int_div(left, right)
        elif op is Opcode.MOD:
            left = self._read(instr.arg1, frame, instr)
            right = self._read(instr.arg2, frame, instr)
            if right == 0:
                raise self._runtime_error("modulo by zero", instr)
            quotient = self._int_div(left, right)
            frame.locals[dest.name] = left - quotient * right
        elif op is Opcode.CONCAT:
            frame.locals[dest.name] = (
                self._text(self._read(instr.arg1, frame, instr))
                + self._text(self._read(instr.arg2, frame, instr))
            )

        elif op is Opcode.NEG:
            frame.locals[dest.name] = -self._read(instr.arg1, frame, instr)
        elif op is Opcode.NOT:
            frame.locals[dest.name] = (
                1 if self._read(instr.arg1, frame, instr) == 0 else 0
            )

        elif op in _COMPARISON_OPS:
            left = self._read(instr.arg1, frame, instr)
            right = self._read(instr.arg2, frame, instr)
            frame.locals[dest.name] = 1 if _COMPARISON_OPS[op](left, right) else 0
        elif op is Opcode.AND:
            left = self._read(instr.arg1, frame, instr)
            right = self._read(instr.arg2, frame, instr)
            frame.locals[dest.name] = 1 if (left != 0 and right != 0) else 0
        elif op is Opcode.OR:
            left = self._read(instr.arg1, frame, instr)
            right = self._read(instr.arg2, frame, instr)
            frame.locals[dest.name] = 1 if (left != 0 or right != 0) else 0

        elif op is Opcode.INPUT:
            self._execute_input(instr, frame)
        elif op is Opcode.PRINT:
            value = self._read(instr.arg1, frame, instr)
            self._output_parts.append(self._text(value))
            self._output_parts.append("\n")

        elif op is Opcode.PARAM:
            self._arg_stack.append(self._read(instr.arg1, frame, instr))
        elif op is Opcode.CALL:
            self._execute_call(instr, stack, program)

        elif op is Opcode.RETURN:
            value = (
                None
                if instr.arg1 is None
                else self._read(instr.arg1, frame, instr)
            )
            self._pop_frame(frame, value, stack)

        elif op is Opcode.LABEL:
            pass  # jump target only
        elif op is Opcode.GOTO:
            frame.pc = frame.labels[instr.arg1.name]
        elif op is Opcode.IF_FALSE:
            if self._read(instr.arg1, frame, instr) == 0:
                frame.pc = frame.labels[instr.arg2.name]

        else:  # pragma: no cover - the opcode set is closed
            raise TypeError(f"unknown opcode: {op!r}")

    # ------------------------------------------------------------------
    # Calls and input
    # ------------------------------------------------------------------
    def _execute_call(
        self, instr: Instruction, stack: List[_Frame], program: TACProgram
    ) -> None:
        name = instr.arg1.name
        argc = instr.arg2.value
        callee = program.functions.get(name)
        if callee is None:
            raise self._runtime_error(
                f"call to undefined function '{name}'", instr
            )
        if len(self._arg_stack) < argc:
            raise self._runtime_error(
                f"argument stack underflow while calling '{name}'", instr
            )
        args = [self._arg_stack.pop() for _ in range(argc)]
        args.reverse()  # restore left-to-right order

        if len(stack) >= self.max_depth:
            raise self._runtime_error("maximum call depth exceeded", instr)

        new_frame = self._make_frame(callee, instr.dest)
        for param, value in zip(callee.params, args):
            new_frame.locals[param.name] = value
        stack.append(new_frame)

    def _execute_input(self, instr: Instruction, frame: _Frame) -> None:
        prompt = instr.arg1.value
        line = self._obtain_input_line(prompt)
        if line is None:
            raise self._runtime_error("no more input available (EOF)", instr)
        frame.locals[instr.dest.name] = self._convert_input(
            line, instr.arg2.name, instr
        )

    def _obtain_input_line(self, prompt: str) -> Optional[str]:
        # Prompts are part of the captured output stream (no newline).
        self._output_parts.append(prompt)
        if self._input_source is None:
            print(prompt, end="", flush=True)
            try:
                return input()
            except EOFError:
                return None
        if callable(self._input_source):
            try:
                return self._input_source(prompt)
            except EOFError:
                return None
        try:
            return next(self._input_iter)
        except StopIteration:
            return None

    def _convert_input(
        self, line: str, type_name: str, instr: Instruction
    ) -> object:
        if type_name == _T_ADAD:
            try:
                return int(line.strip())
            except ValueError:
                raise self._runtime_error(
                    f"invalid integer input: {line.strip()!r}", instr
                )
        if type_name == _T_JUMLA:
            return _strip_line_ending(line)
        if type_name == _T_HARF:
            text = _strip_line_ending(line)
            if len(text) != 1:
                raise self._runtime_error(
                    "'harf' input must be exactly one character, got "
                    f"{len(text)}",
                    instr,
                )
            return text
        raise TypeError(f"unknown input type: {type_name!r}")

    # ------------------------------------------------------------------
    # Arithmetic helper
    # ------------------------------------------------------------------
    @staticmethod
    def _int_div(left: int, right: int) -> int:
        """Integer division truncating toward zero."""
        quotient = abs(left) // abs(right)
        if (left < 0) != (right < 0):
            quotient = -quotient
        return quotient


def _strip_line_ending(line: str) -> str:
    """Remove a trailing CR/LF only, preserving all other characters."""
    if line.endswith("\r\n"):
        return line[:-2]
    if line.endswith("\n") or line.endswith("\r"):
        return line[:-1]
    return line


_COMPARISON_OPS: Dict[Opcode, Callable[[object, object], bool]] = {
    Opcode.EQ: lambda a, b: a == b,
    Opcode.NE: lambda a, b: a != b,
    Opcode.LT: lambda a, b: a < b,
    Opcode.GT: lambda a, b: a > b,
    Opcode.LE: lambda a, b: a <= b,
    Opcode.GE: lambda a, b: a >= b,
}


def interpret(
    program: TACProgram,
    *,
    input_source: InputSource = None,
    max_steps: Optional[int] = _DEFAULT_MAX_STEPS,
    max_depth: int = _DEFAULT_MAX_DEPTH,
) -> ExecutionResult:
    """Execute a TAC program and return its :class:`ExecutionResult`."""
    return Interpreter(
        input_source, max_steps=max_steps, max_depth=max_depth
    ).interpret(program)


def run(
    source: str,
    *,
    input_source: InputSource = None,
    max_steps: Optional[int] = _DEFAULT_MAX_STEPS,
    max_depth: int = _DEFAULT_MAX_DEPTH,
) -> ExecutionResult:
    """Compile and execute Roman Urdu *source* end to end.

    Runs the parser, semantic analyzer, TAC generator and interpreter. If
    semantic analysis fails, raises :class:`SemanticAnalysisError` carrying the
    **complete** error list on its ``errors`` attribute.
    """
    program = parse(source)
    result = analyze(program)
    if not result.ok:
        raise SemanticAnalysisError(result.errors)
    tac_program = generate(program)
    return interpret(
        tac_program,
        input_source=input_source,
        max_steps=max_steps,
        max_depth=max_depth,
    )
