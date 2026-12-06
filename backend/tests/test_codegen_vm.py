"""Tests for bytecode code generator and stack VM."""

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
from compiler.codegen import generate_bytecode
from compiler.vm import VirtualMachine


def test_constant_pool_keeps_bool_and_int_distinct() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("a", LiteralExpr(1, "number", "l1"), "a1"),
            VarAssign("b", LiteralExpr(True, "bool", "l2"), "a2"),
            VarAssign("c", LiteralExpr(0, "number", "l3"), "a3"),
            VarAssign("d", LiteralExpr(False, "bool", "l4"), "a4"),
            PrintStmt(VarRef("a", "r1"), "p1"),
            PrintStmt(VarRef("b", "r2"), "p2"),
            PrintStmt(VarRef("c", "r3"), "p3"),
            PrintStmt(VarRef("d", "r4"), "p4"),
        ],
    )
    bc = generate_bytecode(program)
    assert len(bc.constants) == 4
    result = VirtualMachine().run(bc)
    assert result.success is True
    assert result.output == ["1", "true", "0", "false"]
    assert result.final_variables == {"a": 1, "b": True, "c": 0, "d": False}


def test_fibonacci_via_repeat_loop() -> None:
    # Compute first 7 Fibonacci numbers: 0, 1, 1, 2, 3, 5, 8
    program = Program(
        block_id="s1",
        body=[
            VarAssign("a", LiteralExpr(0, "number", "l1"), "a1"),
            VarAssign("b", LiteralExpr(1, "number", "l2"), "a2"),
            RepeatStmt(
                times=LiteralExpr(7, "number", "l3"),
                body=[
                    PrintStmt(VarRef("a", "r1"), "p1"),
                    VarAssign("next", BinaryOp("ADD", VarRef("a", "r2"), VarRef("b", "r3"), "op1"), "a3"),
                    VarAssign("a", VarRef("b", "r4"), "a4"),
                    VarAssign("b", VarRef("next", "r5"), "a5"),
                ],
                block_id="rep1",
            ),
        ],
    )
    bc = generate_bytecode(program)
    res = VirtualMachine().run(bc)
    assert res.success is True
    assert res.output == ["0", "1", "1", "2", "3", "5", "8"]
    # Internal __repeat_* counter must not leak into final_variables
    assert all(not k.startswith("__repeat_") for k in res.final_variables)


def test_nested_repeat_loops() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("total", LiteralExpr(0, "number", "l0"), "a0"),
            RepeatStmt(
                times=LiteralExpr(3, "number", "l1"),
                body=[
                    RepeatStmt(
                        times=LiteralExpr(4, "number", "l2"),
                        body=[
                            VarAssign(
                                "total",
                                BinaryOp("ADD", VarRef("total", "rt"), LiteralExpr(1, "number", "l3"), "op1"),
                                "a1",
                            )
                        ],
                        block_id="rep_inner",
                    )
                ],
                block_id="rep_outer",
            ),
            PrintStmt(VarRef("total", "rt2"), "p1"),
        ],
    )
    bc = generate_bytecode(program)
    res = VirtualMachine().run(bc)
    assert res.success is True
    assert res.output == ["12"]


def test_while_and_if_else_and_logic() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("n", LiteralExpr(1, "number", "l1"), "a1"),
            WhileStmt(
                condition=BinaryOp("LTE", VarRef("n", "rn1"), LiteralExpr(4, "number", "l2"), "cmp1"),
                body=[
                    IfStmt(
                        condition=BinaryOp(
                            "EQ",
                            BinaryOp("MOD", VarRef("n", "rn2"), LiteralExpr(2, "number", "l3"), "mod1"),
                            LiteralExpr(0, "number", "l4"),
                            "cmp2",
                        ),
                        then_body=[PrintStmt(LiteralExpr("even", "string", "ls1"), "p1")],
                        else_body=[PrintStmt(LiteralExpr("odd", "string", "ls2"), "p2")],
                        block_id="if1",
                    ),
                    VarAssign(
                        "n",
                        BinaryOp("ADD", VarRef("n", "rn3"), LiteralExpr(1, "number", "l5"), "add1"),
                        "a2",
                    ),
                ],
                block_id="wh1",
            ),
            PrintStmt(UnaryOp("NOT", LiteralExpr(False, "bool", "lb1"), "not1"), "p3"),
        ],
    )
    bc = generate_bytecode(program)
    res = VirtualMachine().run(bc)
    assert res.success is True
    assert res.output == ["odd", "even", "odd", "even", "true"]


def test_division_by_zero_returns_runtime_diagnostic() -> None:
    program = Program(
        block_id="s1",
        body=[
            PrintStmt(
                BinaryOp("DIV", LiteralExpr(10, "number", "l1"), LiteralExpr(0, "number", "l2"), "div_blk"),
                "p1",
            )
        ],
    )
    bc = generate_bytecode(program)
    res = VirtualMachine().run(bc)
    assert res.success is False
    assert len(res.diagnostics) == 1
    assert res.diagnostics[0].stage == "runtime"
    assert res.diagnostics[0].block_id == "div_blk"
    assert "Division by zero" in res.diagnostics[0].message


def test_infinite_loop_step_limit_guard() -> None:
    program = Program(
        block_id="s1",
        body=[
            WhileStmt(
                condition=LiteralExpr(True, "bool", "l1"),
                body=[],
                block_id="inf_loop",
            )
        ],
    )
    bc = generate_bytecode(program)
    res = VirtualMachine(max_steps=50).run(bc)
    assert res.success is False
    assert res.steps == 50
    assert len(res.diagnostics) == 1
    assert res.diagnostics[0].stage == "runtime"
    assert "maximum step limit" in res.diagnostics[0].message
