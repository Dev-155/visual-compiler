"""Tests for semantic analyzer (scoping, symbol table, static type checking)."""

from compiler.ast_nodes import (
    BinaryOp,
    IfStmt,
    LiteralExpr,
    PrintStmt,
    Program,
    RepeatStmt,
    UnaryOp,
    VarAssign,
    VarRef,
    WhileStmt,
)
from compiler.semantic import analyze_program


def test_valid_program_builds_symbol_table() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("count", LiteralExpr(3, "number", "l1"), "a1"),
            VarAssign("msg", LiteralExpr("ok", "string", "l2"), "a2"),
            VarAssign("flag", LiteralExpr(True, "bool", "l3"), "a3"),
            RepeatStmt(
                times=VarRef("count", "r1"),
                body=[PrintStmt(VarRef("msg", "r2"), "p1")],
                block_id="rep1",
            ),
        ],
    )
    symbols, diags = analyze_program(program)
    assert diags == []
    assert [(s.name, s.var_type, s.scope_depth) for s in symbols] == [
        ("count", "number", 0),
        ("msg", "string", 0),
        ("flag", "bool", 0),
    ]


def test_undeclared_variable_reports_error_on_block() -> None:
    program = Program(
        block_id="s1",
        body=[PrintStmt(VarRef("missing_var", "ref1"), "p1")],
    )
    _, diags = analyze_program(program)
    assert len(diags) == 1
    assert diags[0].stage == "semantic"
    assert diags[0].block_id == "ref1"
    assert "before being assigned" in diags[0].message


def test_variable_reassignment_type_mismatch() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("x", LiteralExpr(10, "number", "l1"), "a1"),
            VarAssign("x", LiteralExpr("hello", "string", "l2"), "a2"),
        ],
    )
    _, diags = analyze_program(program)
    assert len(diags) == 1
    assert diags[0].block_id == "a2"
    assert "Type mismatch" in diags[0].message


def test_scoped_variable_does_not_leak_outside_if_block() -> None:
    program = Program(
        block_id="s1",
        body=[
            IfStmt(
                condition=LiteralExpr(True, "bool", "c1"),
                then_body=[VarAssign("inner", LiteralExpr(42, "number", "l1"), "a1")],
                else_body=[],
                block_id="if1",
            ),
            PrintStmt(VarRef("inner", "ref_out"), "p1"),
        ],
    )
    symbols, diags = analyze_program(program)
    assert any(s.name == "inner" and s.scope_depth == 1 for s in symbols)
    assert len(diags) == 1
    assert diags[0].block_id == "ref_out"


def test_binary_and_control_type_checks() -> None:
    program = Program(
        block_id="s1",
        body=[
            # number + string -> error
            PrintStmt(
                BinaryOp("ADD", LiteralExpr(10, "number", "l1"), LiteralExpr("hi", "string", "l2"), "add1"),
                "p1",
            ),
            # string + string -> ok
            PrintStmt(
                BinaryOp("ADD", LiteralExpr("a", "string", "l3"), LiteralExpr("b", "string", "l4"), "add2"),
                "p2",
            ),
            # while with number condition -> error
            WhileStmt(condition=LiteralExpr(1, "number", "l5"), body=[], block_id="wh1"),
            # repeat with bool count -> error
            RepeatStmt(times=LiteralExpr(True, "bool", "l6"), body=[], block_id="rep1"),
            # NOT with number -> error
            PrintStmt(UnaryOp("NOT", LiteralExpr(5, "number", "l7"), "not1"), "p3"),
        ],
    )
    _, diags = analyze_program(program)
    assert len(diags) == 4
    assert [d.block_id for d in diags] == ["add1", "wh1", "rep1", "not1"]


def test_invalid_identifier_name_rejected() -> None:
    program = Program(
        block_id="s1",
        body=[VarAssign("123bad", LiteralExpr(1, "number", "l1"), "a1")],
    )
    _, diags = analyze_program(program)
    assert len(diags) == 1
    assert diags[0].block_id == "a1"
