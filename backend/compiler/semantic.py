"""Semantic analyzer with scoped symbol table and static type checking."""

from __future__ import annotations

import re
from dataclasses import dataclass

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
    ValueType,
    VarAssign,
    VarRef,
    WhileStmt,
)
from compiler.errors import Diagnostic

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ARITHMETIC_NUMBER_ONLY = {"SUB", "MUL", "DIV", "MOD"}
_ORDER_COMPARE = {"LT", "LTE", "GT", "GTE"}
_EQ_COMPARE = {"EQ", "NEQ"}
_LOGIC_BINARY = {"AND", "OR"}


@dataclass(frozen=True)
class Symbol:
    """Recorded variable symbol entry."""

    name: str
    var_type: ValueType
    scope_depth: int
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "var_type": self.var_type,
            "scope_depth": self.scope_depth,
            "block_id": self.block_id,
        }


class SymbolTable:
    """Lexically scoped symbol table tracking active scopes and symbol history."""

    def __init__(self) -> None:
        self._scopes: list[dict[str, Symbol]] = [{}]
        self.all_symbols: list[Symbol] = []

    @property
    def depth(self) -> int:
        return len(self._scopes) - 1

    def enter_scope(self) -> None:
        self._scopes.append({})

    def exit_scope(self) -> None:
        if len(self._scopes) > 1:
            self._scopes.pop()

    def lookup(self, name: str) -> Symbol | None:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    def define(self, name: str, var_type: ValueType, block_id: str | None = None) -> Symbol:
        sym = Symbol(name=name, var_type=var_type, scope_depth=self.depth, block_id=block_id)
        self._scopes[-1][name] = sym
        self.all_symbols.append(sym)
        return sym

    def update_type(self, name: str, var_type: ValueType, block_id: str | None = None) -> Symbol | None:
        for depth_idx in range(len(self._scopes) - 1, -1, -1):
            scope = self._scopes[depth_idx]
            if name in scope:
                old = scope[name]
                updated = Symbol(
                    name=name,
                    var_type=var_type,
                    scope_depth=depth_idx,
                    block_id=block_id or old.block_id,
                )
                scope[name] = updated
                for i in range(len(self.all_symbols) - 1, -1, -1):
                    if self.all_symbols[i] == old:
                        self.all_symbols[i] = updated
                        break
                return updated
        return None


class SemanticAnalyzer:
    """Validates variable scoping, identifier names, and static expression types."""

    def __init__(self) -> None:
        self.symbols = SymbolTable()
        self.diagnostics: list[Diagnostic] = []

    def analyze(self, program: Program) -> tuple[list[Symbol], list[Diagnostic]]:
        self.symbols = SymbolTable()
        self.diagnostics = []
        self._analyze_stmts(program.body)
        return self.symbols.all_symbols, self.diagnostics

    def _analyze_stmts(self, stmts: list[Stmt]) -> None:
        for stmt in stmts:
            self._analyze_stmt(stmt)

    def _analyze_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarAssign):
            val_type = self._infer_expr(stmt.value)
            if not _IDENT_RE.match(stmt.name):
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Invalid variable name '{stmt.name}'. Use letters, digits, and '_' (cannot start with a digit).",
                        block_id=stmt.block_id,
                    )
                )
                return

            existing = self.symbols.lookup(stmt.name)
            if existing is None:
                self.symbols.define(stmt.name, val_type, block_id=stmt.block_id)
            elif val_type != "unknown":
                if existing.var_type == "unknown":
                    self.symbols.update_type(stmt.name, val_type, block_id=stmt.block_id)
                elif existing.var_type != val_type:
                    self.diagnostics.append(
                        Diagnostic(
                            "error",
                            "semantic",
                            f"Type mismatch for variable '{stmt.name}': expected {existing.var_type}, got {val_type}.",
                            block_id=stmt.block_id,
                        )
                    )
            return

        if isinstance(stmt, PrintStmt):
            self._infer_expr(stmt.value)
            return

        if isinstance(stmt, IfStmt):
            cond_type = self._infer_expr(stmt.condition)
            if cond_type not in ("bool", "unknown"):
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"'If' condition must be bool, got {cond_type}.",
                        block_id=stmt.block_id,
                    )
                )
            self.symbols.enter_scope()
            self._analyze_stmts(stmt.then_body)
            self.symbols.exit_scope()

            if stmt.else_body:
                self.symbols.enter_scope()
                self._analyze_stmts(stmt.else_body)
                self.symbols.exit_scope()
            return

        if isinstance(stmt, WhileStmt):
            cond_type = self._infer_expr(stmt.condition)
            if cond_type not in ("bool", "unknown"):
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"'While' condition must be bool, got {cond_type}.",
                        block_id=stmt.block_id,
                    )
                )
            self.symbols.enter_scope()
            self._analyze_stmts(stmt.body)
            self.symbols.exit_scope()
            return

        if isinstance(stmt, RepeatStmt):
            times_type = self._infer_expr(stmt.times)
            if times_type not in ("number", "unknown"):
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"'Repeat' count must be number, got {times_type}.",
                        block_id=stmt.block_id,
                    )
                )
            self.symbols.enter_scope()
            self._analyze_stmts(stmt.body)
            self.symbols.exit_scope()
            return

    def _infer_expr(self, expr: Expr) -> ValueType:
        if isinstance(expr, MissingExpr):
            return "unknown"

        if isinstance(expr, LiteralExpr):
            return expr.value_type

        if isinstance(expr, VarRef):
            if not _IDENT_RE.match(expr.name):
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Invalid variable name '{expr.name}'.",
                        block_id=expr.block_id,
                    )
                )
                return "unknown"
            sym = self.symbols.lookup(expr.name)
            if sym is None:
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Variable '{expr.name}' is used before being assigned.",
                        block_id=expr.block_id,
                    )
                )
                return "unknown"
            return sym.var_type

        if isinstance(expr, UnaryOp):
            operand_type = self._infer_expr(expr.operand)
            if expr.op == "NOT":
                if operand_type not in ("bool", "unknown"):
                    self.diagnostics.append(
                        Diagnostic(
                            "error",
                            "semantic",
                            f"Operator 'NOT' requires bool, got {operand_type}.",
                            block_id=expr.block_id,
                        )
                    )
                    return "unknown"
                return "bool" if operand_type == "bool" else "unknown"
            return "unknown"

        if isinstance(expr, BinaryOp):
            left_t = self._infer_expr(expr.left)
            right_t = self._infer_expr(expr.right)
            if left_t == "unknown" or right_t == "unknown":
                return "unknown"

            op = expr.op
            if op == "ADD":
                if left_t == "number" and right_t == "number":
                    return "number"
                if left_t == "string" and right_t == "string":
                    return "string"
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Operator '+' requires (number, number) or (string, string), got ({left_t}, {right_t}).",
                        block_id=expr.block_id,
                    )
                )
                return "unknown"

            if op in _ARITHMETIC_NUMBER_ONLY:
                if left_t == "number" and right_t == "number":
                    return "number"
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Operator '{op}' requires (number, number), got ({left_t}, {right_t}).",
                        block_id=expr.block_id,
                    )
                )
                return "unknown"

            if op in _ORDER_COMPARE:
                if left_t == "number" and right_t == "number":
                    return "bool"
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Comparison '{op}' requires (number, number), got ({left_t}, {right_t}).",
                        block_id=expr.block_id,
                    )
                )
                return "unknown"

            if op in _EQ_COMPARE:
                if left_t == right_t:
                    return "bool"
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Comparison '{op}' requires matching types, got ({left_t}, {right_t}).",
                        block_id=expr.block_id,
                    )
                )
                return "unknown"

            if op in _LOGIC_BINARY:
                if left_t == "bool" and right_t == "bool":
                    return "bool"
                self.diagnostics.append(
                    Diagnostic(
                        "error",
                        "semantic",
                        f"Logic operator '{op}' requires (bool, bool), got ({left_t}, {right_t}).",
                        block_id=expr.block_id,
                    )
                )
                return "unknown"

        return "unknown"


def analyze_program(program: Program) -> tuple[list[Symbol], list[Diagnostic]]:
    """Run semantic analysis on a Program AST."""
    return SemanticAnalyzer().analyze(program)
