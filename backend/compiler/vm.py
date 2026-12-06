"""Fast stack-based Virtual Machine for executing compiled bytecode."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any

from compiler.bytecode import BytecodeProgram, OpCode
from compiler.errors import Diagnostic

_UNSET = object()


def format_runtime_value(value: Any) -> str:
    """Format a VM value cleanly for console output."""
    # Check bool before int/float since bool is a subclass of int in Python.
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


@dataclass
class ExecutionResult:
    """Result returned by running a BytecodeProgram on the VirtualMachine."""

    success: bool
    output: list[str] = field(default_factory=list)
    steps: int = 0
    elapsed_ms: float = 0.0
    final_variables: dict[str, Any] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "output": self.output,
            "steps": self.steps,
            "elapsed_ms": round(self.elapsed_ms, 3),
            "final_variables": self.final_variables,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
        }


class VirtualMachine:
    """Stack-based bytecode interpreter with step, memory, and numeric overflow protection."""

    def __init__(
        self,
        max_steps: int = 100_000,
        max_string_length: int = 100_000,
        max_output_lines: int = 10_000,
        max_int_bits: int = 1024,
    ) -> None:
        self.max_steps = max_steps
        self.max_string_length = max_string_length
        self.max_output_lines = max_output_lines
        self.max_int_bits = max_int_bits

    def _normalize_and_check_number(self, value: int | float) -> tuple[int | float, str | None]:
        if isinstance(value, float):
            if not math.isfinite(value):
                return 0, "Numeric overflow or non-finite result."
            if value.is_integer():
                int_val = int(value)
                if int_val.bit_length() > self.max_int_bits:
                    return 0, "Integer overflow: value exceeds safe VM range."
                return int_val, None
            return value, None
        if isinstance(value, int) and not isinstance(value, bool):
            if value.bit_length() > self.max_int_bits:
                return 0, "Integer overflow: value exceeds safe VM range."
        return value, None

    def run(self, program: BytecodeProgram) -> ExecutionResult:
        start_time = time.perf_counter()
        stack: list[Any] = []
        locals_slots: list[Any] = [_UNSET] * len(program.names)
        output: list[str] = []
        diagnostics: list[Diagnostic] = []

        instructions = program.instructions
        constants = program.constants
        ip = 0
        steps = 0

        def fail(message: str, block_id: str | None) -> ExecutionResult:
            diagnostics.append(Diagnostic("error", "runtime", message, block_id=block_id))
            return self._build_result(
                False, output, steps, start_time, program.names, locals_slots, diagnostics
            )

        while 0 <= ip < len(instructions):
            if steps >= self.max_steps:
                return fail(
                    f"Execution aborted: exceeded maximum step limit ({self.max_steps} steps). Check for an infinite loop.",
                    instructions[ip].block_id,
                )

            instr = instructions[ip]
            op = instr.opcode
            steps += 1

            try:
                if op == OpCode.PUSH_CONST:
                    stack.append(constants[instr.arg])  # type: ignore[index]
                    ip += 1

                elif op == OpCode.LOAD_VAR:
                    val = locals_slots[instr.arg]  # type: ignore[index]
                    if val is _UNSET:
                        var_name = program.names[instr.arg]  # type: ignore[index]
                        return fail(
                            f"Variable '{var_name}' was read before initialization at runtime.",
                            instr.block_id,
                        )
                    stack.append(val)
                    ip += 1

                elif op == OpCode.STORE_VAR:
                    locals_slots[instr.arg] = stack.pop()  # type: ignore[index]
                    ip += 1

                elif op == OpCode.POP:
                    stack.pop()
                    ip += 1

                elif op == OpCode.ADD:
                    b = stack.pop()
                    a = stack.pop()
                    if isinstance(a, str) and isinstance(b, str):
                        if len(a) + len(b) > self.max_string_length:
                            return fail(
                                f"String length exceeded maximum limit ({self.max_string_length} characters).",
                                instr.block_id,
                            )
                        stack.append(a + b)
                    else:
                        res, err = self._normalize_and_check_number(a + b)
                        if err:
                            return fail(err, instr.block_id)
                        stack.append(res)
                    ip += 1

                elif op == OpCode.SUB:
                    b = stack.pop()
                    a = stack.pop()
                    res, err = self._normalize_and_check_number(a - b)
                    if err:
                        return fail(err, instr.block_id)
                    stack.append(res)
                    ip += 1

                elif op == OpCode.MUL:
                    b = stack.pop()
                    a = stack.pop()
                    res, err = self._normalize_and_check_number(a * b)
                    if err:
                        return fail(err, instr.block_id)
                    stack.append(res)
                    ip += 1

                elif op == OpCode.DIV:
                    b = stack.pop()
                    a = stack.pop()
                    if b == 0:
                        return fail("Division by zero.", instr.block_id)
                    res, err = self._normalize_and_check_number(a / b)
                    if err:
                        return fail(err, instr.block_id)
                    stack.append(res)
                    ip += 1

                elif op == OpCode.MOD:
                    b = stack.pop()
                    a = stack.pop()
                    if b == 0:
                        return fail("Modulo by zero.", instr.block_id)
                    res, err = self._normalize_and_check_number(a % b)
                    if err:
                        return fail(err, instr.block_id)
                    stack.append(res)
                    ip += 1

                elif op == OpCode.CMP_EQ:
                    b = stack.pop()
                    a = stack.pop()
                    eq = (
                        (type(a) is type(b) and a == b)
                        if (isinstance(a, bool) or isinstance(b, bool))
                        else (a == b)
                    )
                    stack.append(eq)
                    ip += 1

                elif op == OpCode.CMP_NEQ:
                    b = stack.pop()
                    a = stack.pop()
                    eq = (
                        (type(a) is type(b) and a == b)
                        if (isinstance(a, bool) or isinstance(b, bool))
                        else (a == b)
                    )
                    stack.append(not eq)
                    ip += 1

                elif op == OpCode.CMP_LT:
                    b = stack.pop()
                    a = stack.pop()
                    stack.append(a < b)
                    ip += 1

                elif op == OpCode.CMP_LTE:
                    b = stack.pop()
                    a = stack.pop()
                    stack.append(a <= b)
                    ip += 1

                elif op == OpCode.CMP_GT:
                    b = stack.pop()
                    a = stack.pop()
                    stack.append(a > b)
                    ip += 1

                elif op == OpCode.CMP_GTE:
                    b = stack.pop()
                    a = stack.pop()
                    stack.append(a >= b)
                    ip += 1

                elif op == OpCode.AND:
                    b = stack.pop()
                    a = stack.pop()
                    stack.append(bool(a and b))
                    ip += 1

                elif op == OpCode.OR:
                    b = stack.pop()
                    a = stack.pop()
                    stack.append(bool(a or b))
                    ip += 1

                elif op == OpCode.NOT:
                    a = stack.pop()
                    stack.append(not bool(a))
                    ip += 1

                elif op == OpCode.JUMP:
                    target = instr.arg
                    if target is None or not (0 <= target < len(instructions)):
                        return fail(f"Invalid jump target '{target}'.", instr.block_id)
                    ip = target

                elif op == OpCode.JUMP_IF_FALSE:
                    cond = stack.pop()
                    if not cond:
                        target = instr.arg
                        if target is None or not (0 <= target < len(instructions)):
                            return fail(f"Invalid jump target '{target}'.", instr.block_id)
                        ip = target
                    else:
                        ip += 1

                elif op == OpCode.JUMP_IF_FALSE_OR_POP:
                    if not stack[-1]:
                        target = instr.arg
                        if target is None or not (0 <= target < len(instructions)):
                            return fail(f"Invalid jump target '{target}'.", instr.block_id)
                        ip = target
                    else:
                        stack.pop()
                        ip += 1

                elif op == OpCode.JUMP_IF_TRUE_OR_POP:
                    if stack[-1]:
                        target = instr.arg
                        if target is None or not (0 <= target < len(instructions)):
                            return fail(f"Invalid jump target '{target}'.", instr.block_id)
                        ip = target
                    else:
                        stack.pop()
                        ip += 1

                elif op == OpCode.PRINT:
                    val = stack.pop()
                    if len(output) >= self.max_output_lines:
                        return fail(
                            f"Output exceeded maximum line limit ({self.max_output_lines} lines).",
                            instr.block_id,
                        )
                    output.append(format_runtime_value(val))
                    ip += 1

                elif op == OpCode.HALT:
                    break

                else:
                    return fail(f"Unknown opcode '{op}'.", instr.block_id)

            except Exception as exc:
                return fail(f"Runtime error: {exc}", instr.block_id)

        return self._build_result(
            True, output, steps, start_time, program.names, locals_slots, diagnostics
        )

    def _build_result(
        self,
        success: bool,
        output: list[str],
        steps: int,
        start_time: float,
        names: list[str],
        locals_slots: list[Any],
        diagnostics: list[Diagnostic],
    ) -> ExecutionResult:
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        final_vars = {
            name: locals_slots[idx]
            for idx, name in enumerate(names)
            if not name.startswith("$repeat_") and locals_slots[idx] is not _UNSET
        }
        return ExecutionResult(
            success=success,
            output=output,
            steps=steps,
            elapsed_ms=elapsed_ms,
            final_variables=final_vars,
            diagnostics=diagnostics,
        )
