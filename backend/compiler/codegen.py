"""Bytecode generator lowering validated AST nodes to stack VM instructions."""

from __future__ import annotations

from typing import Any

from compiler.ast_nodes import (
    BinaryOp,
    Expr,
    IfStmt,
    LiteralExpr,
    PrintStmt,
    Program,
    RepeatStmt,
    Stmt,
    UnaryOp,
    VarAssign,
    VarRef,
    WhileStmt,
)
from compiler.bytecode import BytecodeProgram, Instruction, OpCode

_BINARY_OP_MAP: dict[str, OpCode] = {
    "ADD": OpCode.ADD,
    "SUB": OpCode.SUB,
    "MUL": OpCode.MUL,
    "DIV": OpCode.DIV,
    "MOD": OpCode.MOD,
    "EQ": OpCode.CMP_EQ,
    "NEQ": OpCode.CMP_NEQ,
    "LT": OpCode.CMP_LT,
    "LTE": OpCode.CMP_LTE,
    "GT": OpCode.CMP_GT,
    "GTE": OpCode.CMP_GTE,
}


class BytecodeGenerator:
    """Emits stack-based bytecode from a semantically valid Program AST."""

    def __init__(self) -> None:
        self._instructions: list[Instruction] = []
        self._constants: list[Any] = []
        self._const_map: dict[tuple[type, Any], int] = {}
        self._names: list[str] = []
        self._name_map: dict[str, int] = {}
        self._repeat_counter: int = 0

    def generate(self, program: Program) -> BytecodeProgram:
        self._instructions = []
        self._constants = []
        self._const_map = {}
        self._names = []
        self._name_map = {}
        self._repeat_counter = 0

        self._emit_stmts(program.body)
        self._emit(OpCode.HALT, block_id=program.block_id)

        return BytecodeProgram(
            instructions=self._instructions,
            constants=self._constants,
            names=self._names,
        )

    def _add_const(self, value: Any) -> int:
        # Key by (type(value), value) so Python's True == 1 / False == 0 never collide.
        key = (type(value), value)
        if key not in self._const_map:
            self._const_map[key] = len(self._constants)
            self._constants.append(value)
        return self._const_map[key]

    def _add_name(self, name: str) -> int:
        if name not in self._name_map:
            self._name_map[name] = len(self._names)
            self._names.append(name)
        return self._name_map[name]

    def _emit(self, opcode: OpCode, arg: int | None = None, block_id: str | None = None) -> int:
        idx = len(self._instructions)
        self._instructions.append(Instruction(opcode=opcode, arg=arg, block_id=block_id))
        return idx

    def _patch(self, instr_index: int, target: int) -> None:
        old = self._instructions[instr_index]
        self._instructions[instr_index] = Instruction(
            opcode=old.opcode,
            arg=target,
            block_id=old.block_id,
        )

    def _emit_stmts(self, stmts: list[Stmt]) -> None:
        for stmt in stmts:
            self._emit_stmt(stmt)

    def _emit_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarAssign):
            self._emit_expr(stmt.value)
            slot = self._add_name(stmt.name)
            self._emit(OpCode.STORE_VAR, slot, block_id=stmt.block_id)
            return

        if isinstance(stmt, PrintStmt):
            self._emit_expr(stmt.value)
            self._emit(OpCode.PRINT, block_id=stmt.block_id)
            return

        if isinstance(stmt, IfStmt):
            self._emit_expr(stmt.condition)
            jump_false_idx = self._emit(OpCode.JUMP_IF_FALSE, 0, block_id=stmt.block_id)
            self._emit_stmts(stmt.then_body)

            if stmt.else_body:
                jump_end_idx = self._emit(OpCode.JUMP, 0, block_id=stmt.block_id)
                self._patch(jump_false_idx, len(self._instructions))
                self._emit_stmts(stmt.else_body)
                self._patch(jump_end_idx, len(self._instructions))
            else:
                self._patch(jump_false_idx, len(self._instructions))
            return

        if isinstance(stmt, WhileStmt):
            loop_start = len(self._instructions)
            self._emit_expr(stmt.condition)
            jump_exit_idx = self._emit(OpCode.JUMP_IF_FALSE, 0, block_id=stmt.block_id)
            self._emit_stmts(stmt.body)
            self._emit(OpCode.JUMP, loop_start, block_id=stmt.block_id)
            self._patch(jump_exit_idx, len(self._instructions))
            return

        if isinstance(stmt, RepeatStmt):
            # Prefix with '$' (disallowed in user identifiers) so user variables can never collide.
            counter_name = f"$repeat_{self._repeat_counter}"
            self._repeat_counter += 1
            counter_slot = self._add_name(counter_name)
            one_idx = self._add_const(1)

            self._emit_expr(stmt.times)
            self._emit(OpCode.STORE_VAR, counter_slot, block_id=stmt.block_id)

            loop_start = len(self._instructions)
            self._emit(OpCode.LOAD_VAR, counter_slot, block_id=stmt.block_id)
            self._emit(OpCode.PUSH_CONST, one_idx, block_id=stmt.block_id)
            self._emit(OpCode.CMP_GTE, block_id=stmt.block_id)
            jump_exit_idx = self._emit(OpCode.JUMP_IF_FALSE, 0, block_id=stmt.block_id)

            self._emit_stmts(stmt.body)

            self._emit(OpCode.LOAD_VAR, counter_slot, block_id=stmt.block_id)
            self._emit(OpCode.PUSH_CONST, one_idx, block_id=stmt.block_id)
            self._emit(OpCode.SUB, block_id=stmt.block_id)
            self._emit(OpCode.STORE_VAR, counter_slot, block_id=stmt.block_id)
            self._emit(OpCode.JUMP, loop_start, block_id=stmt.block_id)

            self._patch(jump_exit_idx, len(self._instructions))
            return

    def _emit_expr(self, expr: Expr) -> None:
        if isinstance(expr, LiteralExpr):
            c_idx = self._add_const(expr.value)
            self._emit(OpCode.PUSH_CONST, c_idx, block_id=expr.block_id)
            return

        if isinstance(expr, VarRef):
            slot = self._add_name(expr.name)
            self._emit(OpCode.LOAD_VAR, slot, block_id=expr.block_id)
            return

        if isinstance(expr, UnaryOp):
            self._emit_expr(expr.operand)
            if expr.op == "NOT":
                self._emit(OpCode.NOT, block_id=expr.block_id)
            return

        if isinstance(expr, BinaryOp):
            if expr.op == "AND":
                self._emit_expr(expr.left)
                short_idx = self._emit(OpCode.JUMP_IF_FALSE_OR_POP, 0, block_id=expr.block_id)
                self._emit_expr(expr.right)
                self._patch(short_idx, len(self._instructions))
                return

            if expr.op == "OR":
                self._emit_expr(expr.left)
                short_idx = self._emit(OpCode.JUMP_IF_TRUE_OR_POP, 0, block_id=expr.block_id)
                self._emit_expr(expr.right)
                self._patch(short_idx, len(self._instructions))
                return

            self._emit_expr(expr.left)
            self._emit_expr(expr.right)
            opcode = _BINARY_OP_MAP[expr.op]
            self._emit(opcode, block_id=expr.block_id)
            return

        raise ValueError(f"Cannot generate bytecode for expression node: {type(expr).__name__}")


def generate_bytecode(program: Program) -> BytecodeProgram:
    """Compile a Program AST into a BytecodeProgram."""
    return BytecodeGenerator().generate(program)
