"""Custom stack-based bytecode instruction set and program container."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class OpCode(str, Enum):
    """Instruction opcodes for the visual compiler stack VM."""

    PUSH_CONST = "PUSH_CONST"
    LOAD_VAR = "LOAD_VAR"
    STORE_VAR = "STORE_VAR"
    POP = "POP"

    ADD = "ADD"
    SUB = "SUB"
    MUL = "MUL"
    DIV = "DIV"
    MOD = "MOD"

    CMP_EQ = "CMP_EQ"
    CMP_NEQ = "CMP_NEQ"
    CMP_LT = "CMP_LT"
    CMP_LTE = "CMP_LTE"
    CMP_GT = "CMP_GT"
    CMP_GTE = "CMP_GTE"

    AND = "AND"
    OR = "OR"
    NOT = "NOT"

    JUMP = "JUMP"
    JUMP_IF_FALSE = "JUMP_IF_FALSE"
    JUMP_IF_FALSE_OR_POP = "JUMP_IF_FALSE_OR_POP"
    JUMP_IF_TRUE_OR_POP = "JUMP_IF_TRUE_OR_POP"

    PRINT = "PRINT"
    HALT = "HALT"


_JUMP_OPCODES = {
    OpCode.JUMP,
    OpCode.JUMP_IF_FALSE,
    OpCode.JUMP_IF_FALSE_OR_POP,
    OpCode.JUMP_IF_TRUE_OR_POP,
}


@dataclass(frozen=True)
class Instruction:
    """Single bytecode instruction with optional integer operand and source block ID."""

    opcode: OpCode
    arg: int | None = None
    block_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "opcode": self.opcode.value,
            "arg": self.arg,
            "block_id": self.block_id,
        }


@dataclass
class BytecodeProgram:
    """Compiled bytecode module containing instructions, constant pool, and variable slots."""

    instructions: list[Instruction]
    constants: list[Any]
    names: list[str]

    def disassemble(self) -> str:
        """Render a human-readable disassembly listing."""
        lines: list[str] = []
        for idx, instr in enumerate(self.instructions):
            op = instr.opcode.value
            if instr.arg is None:
                detail = ""
            elif instr.opcode == OpCode.PUSH_CONST:
                val = self.constants[instr.arg]
                detail = f"{instr.arg} ({val!r})"
            elif instr.opcode in (OpCode.LOAD_VAR, OpCode.STORE_VAR):
                name = self.names[instr.arg]
                detail = f"{instr.arg} ({name})"
            elif instr.opcode in _JUMP_OPCODES:
                detail = f"-> {instr.arg:04d}"
            else:
                detail = str(instr.arg)
            line = f"{idx:04d}  {op:<22} {detail}".rstrip()
            lines.append(line)
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "instructions": [
                {
                    "index": idx,
                    "opcode": instr.opcode.value,
                    "arg": instr.arg,
                    "block_id": instr.block_id,
                    "comment": self._format_comment(instr),
                }
                for idx, instr in enumerate(self.instructions)
            ],
            "constants": list(self.constants),
            "names": list(self.names),
            "disassembly": self.disassemble(),
        }

    def _format_comment(self, instr: Instruction) -> str | None:
        if instr.arg is None:
            return None
        if instr.opcode == OpCode.PUSH_CONST and 0 <= instr.arg < len(self.constants):
            return repr(self.constants[instr.arg])
        if instr.opcode in (OpCode.LOAD_VAR, OpCode.STORE_VAR) and 0 <= instr.arg < len(self.names):
            return self.names[instr.arg]
        if instr.opcode in _JUMP_OPCODES:
            return f"-> {instr.arg:04d}"
        return None
