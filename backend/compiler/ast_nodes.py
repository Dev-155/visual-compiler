"""Typed Abstract Syntax Tree (AST) node definitions."""

from dataclasses import dataclass
from typing import Literal, Union

ValueType = Literal["number", "string", "bool", "unknown"]


@dataclass
class LiteralExpr:
    """Constant literal expression (number, string, or boolean)."""

    value: Union[int, float, str, bool]
    value_type: Literal["number", "string", "bool"]
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "Literal",
            "value": self.value,
            "value_type": self.value_type,
            "block_id": self.block_id,
        }


# Alias matching plan name while avoiding shadowing Python builtins if needed
Literal = LiteralExpr


@dataclass
class VarRef:
    """Variable lookup expression."""

    name: str
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "VarRef",
            "name": self.name,
            "block_id": self.block_id,
        }


@dataclass
class BinaryOp:
    """Binary arithmetic, comparison, or boolean operation."""

    op: str
    left: "Expr"
    right: "Expr"
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "BinaryOp",
            "op": self.op,
            "left": self.left.to_dict(),
            "right": self.right.to_dict(),
            "block_id": self.block_id,
        }


@dataclass
class UnaryOp:
    """Unary operation (e.g., NOT)."""

    op: str
    operand: "Expr"
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "UnaryOp",
            "op": self.op,
            "operand": self.operand.to_dict(),
            "block_id": self.block_id,
        }


@dataclass
class MissingExpr:
    """Placeholder expression inserted when a required block input is empty."""

    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "MissingExpr",
            "block_id": self.block_id,
        }


Expr = Union[LiteralExpr, VarRef, BinaryOp, UnaryOp, MissingExpr]


@dataclass
class VarAssign:
    """Variable declaration or assignment statement."""

    name: str
    value: Expr
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "VarAssign",
            "name": self.name,
            "value": self.value.to_dict(),
            "block_id": self.block_id,
        }


@dataclass
class IfStmt:
    """Conditional branch statement with optional else body."""

    condition: Expr
    then_body: list["Stmt"]
    else_body: list["Stmt"]
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "IfStmt",
            "condition": self.condition.to_dict(),
            "then_body": [stmt.to_dict() for stmt in self.then_body],
            "else_body": [stmt.to_dict() for stmt in self.else_body],
            "block_id": self.block_id,
        }


@dataclass
class WhileStmt:
    """Condition-controlled loop statement."""

    condition: Expr
    body: list["Stmt"]
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "WhileStmt",
            "condition": self.condition.to_dict(),
            "body": [stmt.to_dict() for stmt in self.body],
            "block_id": self.block_id,
        }


@dataclass
class RepeatStmt:
    """Count-controlled loop statement (repeat N times)."""

    times: Expr
    body: list["Stmt"]
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "RepeatStmt",
            "times": self.times.to_dict(),
            "body": [stmt.to_dict() for stmt in self.body],
            "block_id": self.block_id,
        }


@dataclass
class PrintStmt:
    """Output statement printing an evaluated expression."""

    value: Expr
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "PrintStmt",
            "value": self.value.to_dict(),
            "block_id": self.block_id,
        }


Stmt = Union[VarAssign, IfStmt, WhileStmt, RepeatStmt, PrintStmt]


@dataclass
class Program:
    """Top-level program AST rooted at program_start."""

    body: list[Stmt]
    block_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "node": "Program",
            "block_id": self.block_id,
            "body": [stmt.to_dict() for stmt in self.body],
        }
