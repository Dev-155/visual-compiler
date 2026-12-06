"""Parser converting Google Blockly JSON serialization into a typed AST."""

from __future__ import annotations

import math
from typing import Any

from compiler.ast_nodes import (
    BinaryOp,
    Expr,
    IfStmt,
    LiteralExpr,
    MissingExpr,
    PrintStmt,
    Program,
    RepeatStmt,
    Stmt,
    UnaryOp,
    VarAssign,
    VarRef,
    WhileStmt,
)
from compiler.errors import Diagnostic

_MATH_OPS = {"ADD", "SUB", "MUL", "DIV", "MOD"}
_COMPARE_OPS = {"EQ", "NEQ", "LT", "LTE", "GT", "GTE"}
_LOGIC_OPS = {"AND", "OR"}


class BlocklyParser:
    """Walks Blockly JSON trees and builds an AST while collecting diagnostics."""

    def __init__(self, max_depth: int = 200) -> None:
        self.max_depth = max_depth
        self.diagnostics: list[Diagnostic] = []
        self._active_ids: set[int] = set()

    def parse(self, workspace_json: dict[str, Any]) -> tuple[Program | None, list[Diagnostic]]:
        self.diagnostics = []
        self._active_ids = set()

        if not isinstance(workspace_json, dict):
            self.diagnostics.append(
                Diagnostic("error", "parser", "Workspace payload must be a JSON object.")
            )
            return None, self.diagnostics

        blocks_container = workspace_json.get("blocks", {})
        if not isinstance(blocks_container, dict):
            self.diagnostics.append(
                Diagnostic("error", "parser", "Workspace 'blocks' field must be an object.")
            )
            return None, self.diagnostics

        top_blocks = blocks_container.get("blocks", [])
        if not isinstance(top_blocks, list):
            self.diagnostics.append(
                Diagnostic("error", "parser", "Workspace 'blocks.blocks' field must be a list.")
            )
            return None, self.diagnostics

        start_blocks = [b for b in top_blocks if isinstance(b, dict) and b.get("type") == "program_start"]
        other_top = [b for b in top_blocks if isinstance(b, dict) and b.get("type") != "program_start"]

        if not start_blocks:
            self.diagnostics.append(
                Diagnostic(
                    "error",
                    "parser",
                    "Missing 'on start' block. Add an 'on start' hat block to begin your program.",
                )
            )
            return None, self.diagnostics

        if len(start_blocks) > 1:
            for extra in start_blocks[1:]:
                self.diagnostics.append(
                    Diagnostic(
                        "warning",
                        "parser",
                        "Multiple 'on start' blocks found; only the first one will be compiled.",
                        block_id=extra.get("id"),
                    )
                )

        for orphan in other_top:
            self.diagnostics.append(
                Diagnostic(
                    "warning",
                    "parser",
                    f"Disconnected top-level block '{orphan.get('type', 'unknown')}' is not attached to 'on start' and will be ignored.",
                    block_id=orphan.get("id"),
                )
            )

        entry = start_blocks[0]
        entry_id = entry.get("id")
        if entry.get("enabled") is False:
            self.diagnostics.append(
                Diagnostic(
                    "warning",
                    "parser",
                    "Entry block 'on start' is disabled; no statements will be compiled.",
                    block_id=entry_id,
                )
            )
            return Program(body=[], block_id=entry_id), self.diagnostics

        self._active_ids.add(id(entry))
        try:
            first_stmt_block = self._extract_next_block(entry)
            body = self._parse_stmt_chain(first_stmt_block, depth=0)
        finally:
            self._active_ids.discard(id(entry))
        return Program(body=body, block_id=entry_id), self.diagnostics

    def _get_fields(self, block: dict[str, Any]) -> dict[str, Any]:
        fields = block.get("fields")
        return fields if isinstance(fields, dict) else {}

    def _extract_next_block(self, block: dict[str, Any]) -> dict[str, Any] | None:
        next_obj = block.get("next")
        if isinstance(next_obj, dict):
            nxt = next_obj.get("block")
            if isinstance(nxt, dict):
                return nxt
        return None

    def _extract_input_block(self, block: dict[str, Any], input_name: str) -> dict[str, Any] | None:
        inputs = block.get("inputs")
        if not isinstance(inputs, dict):
            return None
        input_obj = inputs.get(input_name)
        if not isinstance(input_obj, dict):
            return None
        target = input_obj.get("block") or input_obj.get("shadow")
        return target if isinstance(target, dict) else None

    def _parse_stmt_chain(self, block: dict[str, Any] | None, depth: int) -> list[Stmt]:
        if depth > self.max_depth:
            self.diagnostics.append(
                Diagnostic(
                    "error",
                    "parser",
                    f"Program nesting exceeded maximum depth ({self.max_depth}).",
                    block_id=block.get("id") if isinstance(block, dict) else None,
                )
            )
            return []

        stmts: list[Stmt] = []
        current = block
        seen_chain: list[int] = []
        try:
            while current is not None:
                obj_id = id(current)
                if obj_id in self._active_ids:
                    self.diagnostics.append(
                        Diagnostic(
                            "error",
                            "parser",
                            "Cyclic block connection detected in statement chain.",
                            block_id=current.get("id"),
                        )
                    )
                    break

                self._active_ids.add(obj_id)
                seen_chain.append(obj_id)

                if current.get("enabled") is False:
                    self.diagnostics.append(
                        Diagnostic(
                            "warning",
                            "parser",
                            f"Disabled block '{current.get('type', 'unknown')}' was skipped.",
                            block_id=current.get("id"),
                        )
                    )
                else:
                    stmt = self._parse_stmt(current, depth)
                    if stmt is not None:
                        stmts.append(stmt)

                current = self._extract_next_block(current)
        finally:
            for obj_id in seen_chain:
                self._active_ids.discard(obj_id)

        return stmts

    def _parse_stmt(self, block: dict[str, Any], depth: int) -> Stmt | None:
        btype = block.get("type")
        bid = block.get("id")
        fields = self._get_fields(block)

        if btype == "var_set":
            name = str(fields.get("NAME", "")).strip()
            value_expr = self._parse_required_expr(block, "VALUE", "variable assignment value", depth + 1)
            return VarAssign(name=name, value=value_expr, block_id=bid)

        if btype == "io_print":
            value_expr = self._parse_required_expr(block, "VALUE", "print value", depth + 1)
            return PrintStmt(value=value_expr, block_id=bid)

        if btype == "control_if":
            cond = self._parse_required_expr(block, "COND", "if condition", depth + 1)
            then_body = self._parse_stmt_chain(self._extract_input_block(block, "DO"), depth + 1)
            return IfStmt(condition=cond, then_body=then_body, else_body=[], block_id=bid)

        if btype == "control_if_else":
            cond = self._parse_required_expr(block, "COND", "if/else condition", depth + 1)
            then_body = self._parse_stmt_chain(self._extract_input_block(block, "DO"), depth + 1)
            else_body = self._parse_stmt_chain(self._extract_input_block(block, "ELSE"), depth + 1)
            return IfStmt(condition=cond, then_body=then_body, else_body=else_body, block_id=bid)

        if btype == "control_while":
            cond = self._parse_required_expr(block, "COND", "while condition", depth + 1)
            body = self._parse_stmt_chain(self._extract_input_block(block, "DO"), depth + 1)
            return WhileStmt(condition=cond, body=body, block_id=bid)

        if btype == "control_repeat":
            times = self._parse_required_expr(block, "TIMES", "repeat count", depth + 1)
            body = self._parse_stmt_chain(self._extract_input_block(block, "DO"), depth + 1)
            return RepeatStmt(times=times, body=body, block_id=bid)

        self.diagnostics.append(
            Diagnostic(
                "error",
                "parser",
                f"Unsupported statement block type '{btype}'.",
                block_id=bid,
            )
        )
        return None

    def _parse_required_expr(
        self, parent: dict[str, Any], input_name: str, label: str, depth: int
    ) -> Expr:
        parent_id = parent.get("id")
        child = self._extract_input_block(parent, input_name)
        if child is None:
            self.diagnostics.append(
                Diagnostic(
                    "error",
                    "parser",
                    f"Missing {label} input '{input_name}'.",
                    block_id=parent_id,
                )
            )
            return MissingExpr(block_id=parent_id)
        return self._parse_expr(child, depth)

    def _parse_expr(self, block: dict[str, Any], depth: int) -> Expr:
        bid = block.get("id")
        if depth > self.max_depth:
            self.diagnostics.append(
                Diagnostic(
                    "error",
                    "parser",
                    f"Expression nesting exceeded maximum depth ({self.max_depth}).",
                    block_id=bid,
                )
            )
            return MissingExpr(block_id=bid)

        obj_id = id(block)
        if obj_id in self._active_ids:
            self.diagnostics.append(
                Diagnostic(
                    "error",
                    "parser",
                    "Cyclic block connection detected in expression.",
                    block_id=bid,
                )
            )
            return MissingExpr(block_id=bid)

        self._active_ids.add(obj_id)
        try:
            btype = block.get("type")
            if block.get("enabled") is False:
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "parser",
                        f"Expression block '{btype or 'unknown'}' is disabled.",
                        block_id=bid,
                    )
                )
                return MissingExpr(block_id=bid)

            fields = self._get_fields(block)

            if btype == "literal_number":
                raw = fields.get("VALUE", 0)
                if isinstance(raw, bool):
                    val: int | float = int(raw)
                elif isinstance(raw, (int, float)):
                    if not math.isfinite(raw):
                        self.diagnostics.append(
                            Diagnostic(
                                "error",
                                "parser",
                                "Number literal must be a finite number.",
                                block_id=bid,
                            )
                        )
                        return MissingExpr(block_id=bid)
                    val = int(raw) if isinstance(raw, float) and raw.is_integer() else raw
                else:
                    try:
                        num = float(raw)
                    except (TypeError, ValueError):
                        self.diagnostics.append(
                            Diagnostic(
                                "error",
                                "parser",
                                f"Invalid number literal '{raw}'.",
                                block_id=bid,
                            )
                        )
                        return MissingExpr(block_id=bid)
                    if not math.isfinite(num):
                        self.diagnostics.append(
                            Diagnostic(
                                "error",
                                "parser",
                                "Number literal must be a finite number.",
                                block_id=bid,
                            )
                        )
                        return MissingExpr(block_id=bid)
                    val = int(num) if num.is_integer() else num
                return LiteralExpr(value=val, value_type="number", block_id=bid)

            if btype == "literal_string":
                raw = fields.get("VALUE", "")
                return LiteralExpr(value=str(raw), value_type="string", block_id=bid)

            if btype == "literal_boolean":
                raw = fields.get("VALUE", "TRUE")
                if isinstance(raw, bool):
                    bval = raw
                elif isinstance(raw, str) and raw.upper() in {"TRUE", "FALSE"}:
                    bval = raw.upper() == "TRUE"
                else:
                    self.diagnostics.append(
                        Diagnostic(
                            "error",
                            "parser",
                            f"Invalid boolean literal '{raw}'.",
                            block_id=bid,
                        )
                    )
                    return MissingExpr(block_id=bid)
                return LiteralExpr(value=bval, value_type="bool", block_id=bid)

            if btype == "var_get":
                name = str(fields.get("NAME", "")).strip()
                return VarRef(name=name, block_id=bid)

            if btype == "math_binary":
                op = str(fields.get("OP", "ADD")).upper()
                if op not in _MATH_OPS:
                    self.diagnostics.append(
                        Diagnostic("error", "parser", f"Unknown math operator '{op}'.", block_id=bid)
                    )
                left = self._parse_required_expr(block, "A", "left operand", depth + 1)
                right = self._parse_required_expr(block, "B", "right operand", depth + 1)
                return BinaryOp(op=op, left=left, right=right, block_id=bid)

            if btype == "compare_binary":
                op = str(fields.get("OP", "EQ")).upper()
                if op not in _COMPARE_OPS:
                    self.diagnostics.append(
                        Diagnostic(
                            "error",
                            "parser",
                            f"Unknown comparison operator '{op}'.",
                            block_id=bid,
                        )
                    )
                left = self._parse_required_expr(block, "A", "left operand", depth + 1)
                right = self._parse_required_expr(block, "B", "right operand", depth + 1)
                return BinaryOp(op=op, left=left, right=right, block_id=bid)

            if btype == "logic_binary":
                op = str(fields.get("OP", "AND")).upper()
                if op not in _LOGIC_OPS:
                    self.diagnostics.append(
                        Diagnostic(
                            "error", "parser", f"Unknown logic operator '{op}'.", block_id=bid
                        )
                    )
                left = self._parse_required_expr(block, "A", "left operand", depth + 1)
                right = self._parse_required_expr(block, "B", "right operand", depth + 1)
                return BinaryOp(op=op, left=left, right=right, block_id=bid)

            if btype == "logic_not":
                operand = self._parse_required_expr(block, "BOOL", "boolean operand", depth + 1)
                return UnaryOp(op="NOT", operand=operand, block_id=bid)

            self.diagnostics.append(
                Diagnostic(
                    "error",
                    "parser",
                    f"Unsupported expression block type '{btype}'.",
                    block_id=bid,
                )
            )
            return MissingExpr(block_id=bid)
        finally:
            self._active_ids.discard(obj_id)


def parse_workspace(workspace_json: dict[str, Any]) -> tuple[Program | None, list[Diagnostic]]:
    """Parse a Blockly workspace JSON dict into a Program AST and diagnostics."""
    return BlocklyParser().parse(workspace_json)
