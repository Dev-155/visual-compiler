"""Extensive condition, edge-case, and resilience tests for the compiler & VM."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import app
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
from compiler.blockly_parser import parse_workspace
from compiler.bytecode import OpCode
from compiler.codegen import generate_bytecode
from compiler.pipeline import compile_and_run
from compiler.semantic import analyze_program
from compiler.vm import VirtualMachine

client = TestClient(app)


def _ws(blocks: list[dict]) -> dict:
    return {"blocks": {"languageVersion": 0, "blocks": blocks}}


# ---------------------------------------------------------------------------
# 1. Short-circuit boolean evaluation & compound boolean expressions
# ---------------------------------------------------------------------------


def test_short_circuit_and_avoids_division_by_zero() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("b", LiteralExpr(0, "number", "l0"), "a0"),
            PrintStmt(
                BinaryOp(
                    "AND",
                    BinaryOp("NEQ", VarRef("b", "rb1"), LiteralExpr(0, "number", "l1"), "cmp1"),
                    BinaryOp(
                        "GT",
                        BinaryOp("DIV", LiteralExpr(10, "number", "l2"), VarRef("b", "rb2"), "div1"),
                        LiteralExpr(1, "number", "l3"),
                        "cmp2",
                    ),
                    "and1",
                ),
                "p1",
            ),
        ],
    )
    _, diags = analyze_program(program)
    assert diags == []
    bc = generate_bytecode(program)
    assert any(i.opcode == OpCode.JUMP_IF_FALSE_OR_POP for i in bc.instructions)
    res = VirtualMachine().run(bc)
    assert res.success is True
    assert res.output == ["false"]


def test_short_circuit_or_avoids_division_by_zero() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("b", LiteralExpr(0, "number", "l0"), "a0"),
            PrintStmt(
                BinaryOp(
                    "OR",
                    BinaryOp("EQ", VarRef("b", "rb1"), LiteralExpr(0, "number", "l1"), "cmp1"),
                    BinaryOp(
                        "GT",
                        BinaryOp("DIV", LiteralExpr(10, "number", "l2"), VarRef("b", "rb2"), "div1"),
                        LiteralExpr(1, "number", "l3"),
                        "cmp2",
                    ),
                    "or1",
                ),
                "p1",
            ),
        ],
    )
    bc = generate_bytecode(program)
    assert any(i.opcode == OpCode.JUMP_IF_TRUE_OR_POP for i in bc.instructions)
    res = VirtualMachine().run(bc)
    assert res.success is True
    assert res.output == ["true"]


def test_compound_boolean_expressions_and_double_negation() -> None:
    # ((true and false) or (not (false or false))) and (not (not true)) -> true
    expr = BinaryOp(
        "AND",
        BinaryOp(
            "OR",
            BinaryOp("AND", LiteralExpr(True, "bool"), LiteralExpr(False, "bool"), "and1"),
            UnaryOp(
                "NOT",
                BinaryOp("OR", LiteralExpr(False, "bool"), LiteralExpr(False, "bool"), "or1"),
                "not1",
            ),
            "or2",
        ),
        UnaryOp("NOT", UnaryOp("NOT", LiteralExpr(True, "bool"), "not2"), "not3"),
        "and2",
    )
    program = Program(block_id="s1", body=[PrintStmt(expr, "p1")])
    _, diags = analyze_program(program)
    assert diags == []
    res = VirtualMachine().run(generate_bytecode(program))
    assert res.success is True
    assert res.output == ["true"]


# ---------------------------------------------------------------------------
# 2. All comparison & equality operators + static type errors
# ---------------------------------------------------------------------------


def test_all_comparison_operators_and_types() -> None:
    program = Program(
        block_id="s1",
        body=[
            PrintStmt(BinaryOp("EQ", LiteralExpr(5, "number"), LiteralExpr(5.0, "number"), "c1"), "p1"),
            PrintStmt(BinaryOp("NEQ", LiteralExpr(-3, "number"), LiteralExpr(3, "number"), "c2"), "p2"),
            PrintStmt(BinaryOp("LT", LiteralExpr(-5, "number"), LiteralExpr(-2, "number"), "c3"), "p3"),
            PrintStmt(BinaryOp("LTE", LiteralExpr(4, "number"), LiteralExpr(4, "number"), "c4"), "p4"),
            PrintStmt(BinaryOp("GT", LiteralExpr(10, "number"), LiteralExpr(2, "number"), "c5"), "p5"),
            PrintStmt(BinaryOp("GTE", LiteralExpr(2, "number"), LiteralExpr(3, "number"), "c6"), "p6"),
            PrintStmt(BinaryOp("EQ", LiteralExpr("abc", "string"), LiteralExpr("abc", "string"), "c7"), "p7"),
            PrintStmt(BinaryOp("NEQ", LiteralExpr("abc", "string"), LiteralExpr("xyz", "string"), "c8"), "p8"),
            PrintStmt(BinaryOp("EQ", LiteralExpr(True, "bool"), LiteralExpr(False, "bool"), "c9"), "p9"),
        ],
    )
    _, diags = analyze_program(program)
    assert diags == []
    res = VirtualMachine().run(generate_bytecode(program))
    assert res.success is True
    assert res.output == ["true", "true", "true", "true", "true", "false", "true", "true", "false"]


def test_semantic_rejects_mixed_equality_and_non_numeric_ordering() -> None:
    program = Program(
        block_id="s1",
        body=[
            PrintStmt(BinaryOp("EQ", LiteralExpr(1, "number"), LiteralExpr("1", "string"), "e1"), "p1"),
            PrintStmt(BinaryOp("NEQ", LiteralExpr(1, "number"), LiteralExpr(True, "bool"), "e2"), "p2"),
            PrintStmt(BinaryOp("LT", LiteralExpr("a", "string"), LiteralExpr("b", "string"), "e3"), "p3"),
            PrintStmt(BinaryOp("GTE", LiteralExpr(True, "bool"), LiteralExpr(False, "bool"), "e4"), "p4"),
        ],
    )
    _, diags = analyze_program(program)
    assert len(diags) == 4
    assert [d.block_id for d in diags] == ["e1", "e2", "e3", "e4"]


# ---------------------------------------------------------------------------
# 3. Numeric normalization, overflow & DoS safeguards
# ---------------------------------------------------------------------------


def test_numeric_normalization_and_decimal_arithmetic() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("div_dec", BinaryOp("DIV", LiteralExpr(7, "number"), LiteralExpr(2, "number"), "d1"), "a1"),
            VarAssign("sum_whole", BinaryOp("ADD", LiteralExpr(1.5, "number"), LiteralExpr(1.5, "number"), "d2"), "a2"),
            VarAssign("neg_zero", BinaryOp("DIV", LiteralExpr(0, "number"), LiteralExpr(-5, "number"), "d3"), "a3"),
            VarAssign("neg_mul", BinaryOp("MUL", LiteralExpr(-4, "number"), LiteralExpr(-2.5, "number"), "d4"), "a4"),
            PrintStmt(VarRef("div_dec"), "p1"),
            PrintStmt(VarRef("sum_whole"), "p2"),
            PrintStmt(VarRef("neg_zero"), "p3"),
            PrintStmt(VarRef("neg_mul"), "p4"),
        ],
    )
    res = VirtualMachine().run(generate_bytecode(program))
    assert res.success is True
    assert res.output == ["3.5", "3", "0", "10"]
    assert res.final_variables == {"div_dec": 3.5, "sum_whole": 3, "neg_zero": 0, "neg_mul": 10}
    assert type(res.final_variables["sum_whole"]) is int
    assert type(res.final_variables["neg_zero"]) is int


def test_modulo_by_zero_and_float_overflow() -> None:
    mod_zero = Program(
        block_id="s1",
        body=[PrintStmt(BinaryOp("MOD", LiteralExpr(5, "number"), LiteralExpr(0, "number"), "mod_blk"), "p1")],
    )
    res_mod = VirtualMachine().run(generate_bytecode(mod_zero))
    assert res_mod.success is False
    assert res_mod.diagnostics[0].stage == "runtime"
    assert res_mod.diagnostics[0].block_id == "mod_blk"
    assert "Modulo by zero" in res_mod.diagnostics[0].message

    float_ovf = Program(
        block_id="s1",
        body=[PrintStmt(BinaryOp("MUL", LiteralExpr(1e308, "number"), LiteralExpr(10, "number"), "ovf_blk"), "p1")],
    )
    res_ovf = VirtualMachine().run(generate_bytecode(float_ovf))
    assert res_ovf.success is False
    assert res_ovf.diagnostics[0].stage == "runtime"
    assert res_ovf.diagnostics[0].block_id == "ovf_blk"
    assert "overflow" in res_ovf.diagnostics[0].message.lower()


def test_integer_explosion_guard() -> None:
    # 2^(2^15) exceeds max_int_bits=1024 quickly without hanging Python
    program = Program(
        block_id="s1",
        body=[
            VarAssign("x", LiteralExpr(2, "number"), "a1"),
            RepeatStmt(
                times=LiteralExpr(15, "number"),
                body=[
                    VarAssign(
                        "x",
                        BinaryOp("MUL", VarRef("x"), VarRef("x"), "mul_exp"),
                        "a2",
                    )
                ],
                block_id="rep1",
            ),
        ],
    )
    res = VirtualMachine().run(generate_bytecode(program))
    assert res.success is False
    assert res.diagnostics[0].stage == "runtime"
    assert res.diagnostics[0].block_id == "mul_exp"
    assert "Integer overflow" in res.diagnostics[0].message


def test_string_length_dos_and_output_line_limit_and_unicode() -> None:
    # Doubling string 25 times -> 33M chars if unchecked; VM stops cleanly at max_string_length
    str_dos = Program(
        block_id="s1",
        body=[
            VarAssign("s", LiteralExpr("a", "string"), "a1"),
            RepeatStmt(
                times=LiteralExpr(25, "number"),
                body=[VarAssign("s", BinaryOp("ADD", VarRef("s"), VarRef("s"), "concat_dos"), "a2")],
                block_id="rep1",
            ),
        ],
    )
    res_str = VirtualMachine(max_string_length=1000).run(generate_bytecode(str_dos))
    assert res_str.success is False
    assert res_str.diagnostics[0].stage == "runtime"
    assert res_str.diagnostics[0].block_id == "concat_dos"

    # Output line cap
    out_dos = Program(
        block_id="s1",
        body=[
            RepeatStmt(
                times=LiteralExpr(50, "number"),
                body=[PrintStmt(LiteralExpr("line", "string"), "p_cap")],
                block_id="rep2",
            )
        ],
    )
    res_out = VirtualMachine(max_output_lines=10).run(generate_bytecode(out_dos))
    assert res_out.success is False
    assert res_out.diagnostics[0].block_id == "p_cap"
    assert len(res_out.output) == 10

    # Empty & Unicode strings
    unicode_prog = Program(
        block_id="s1",
        body=[
            PrintStmt(LiteralExpr("", "string"), "p1"),
            PrintStmt(BinaryOp("ADD", LiteralExpr("λ ", "string"), LiteralExpr("→ 🚀", "string"), "c1"), "p2"),
        ],
    )
    res_uni = VirtualMachine().run(generate_bytecode(unicode_prog))
    assert res_uni.success is True
    assert res_uni.output == ["", "λ → 🚀"]


# ---------------------------------------------------------------------------
# 4. Control flow, repeat edge cases, and scoping isolation
# ---------------------------------------------------------------------------


def test_empty_program_and_empty_bodies_and_repeat_edge_cases() -> None:
    empty_prog = Program(block_id="s1", body=[])
    bc_empty = generate_bytecode(empty_prog)
    assert [i.opcode for i in bc_empty.instructions] == [OpCode.HALT]
    res_empty = VirtualMachine().run(bc_empty)
    assert res_empty.success is True
    assert res_empty.output == []

    # repeat 0, repeat -3, repeat 0.4, repeat 2.9, while false, empty if/else
    program = Program(
        block_id="s1",
        body=[
            RepeatStmt(LiteralExpr(0, "number"), [PrintStmt(LiteralExpr("nope0", "string"))], "r0"),
            RepeatStmt(LiteralExpr(-3, "number"), [PrintStmt(LiteralExpr("nopeNeg", "string"))], "rn"),
            RepeatStmt(LiteralExpr(0.4, "number"), [PrintStmt(LiteralExpr("nopeFrac", "string"))], "rf"),
            RepeatStmt(LiteralExpr(2.9, "number"), [PrintStmt(LiteralExpr("ok", "string"))], "r29"),
            WhileStmt(LiteralExpr(False, "bool"), [PrintStmt(LiteralExpr("nopeW", "string"))], "w0"),
            IfStmt(LiteralExpr(True, "bool"), [], [PrintStmt(LiteralExpr("nopeIf", "string"))], "if0"),
        ],
    )
    res = VirtualMachine().run(generate_bytecode(program))
    assert res.success is True
    assert res.output == ["ok", "ok"]


def test_user_var_named_double_underscore_repeat_0_does_not_collide() -> None:
    program = Program(
        block_id="s1",
        body=[
            VarAssign("__repeat_0", LiteralExpr(99, "number"), "a1"),
            RepeatStmt(
                times=LiteralExpr(3, "number"),
                body=[PrintStmt(VarRef("__repeat_0"), "p1")],
                block_id="rep1",
            ),
        ],
    )
    res = VirtualMachine().run(generate_bytecode(program))
    assert res.success is True
    assert res.output == ["99", "99", "99"]
    assert res.final_variables == {"__repeat_0": 99}


def test_deep_control_nesting_and_sibling_scope_isolation() -> None:
    # Sibling if/else: variable defined in then_body does not leak to else_body or outer scope
    sibling_prog = Program(
        block_id="s1",
        body=[
            IfStmt(
                condition=LiteralExpr(True, "bool"),
                then_body=[VarAssign("branch_var", LiteralExpr(1, "number"), "a_then")],
                else_body=[PrintStmt(VarRef("branch_var", "ref_else"), "p_else")],
                block_id="if1",
            )
        ],
    )
    _, diags = analyze_program(sibling_prog)
    assert len(diags) == 1
    assert diags[0].block_id == "ref_else"

    # Deep nesting: repeat -> while -> if -> print
    deep_prog = Program(
        block_id="s1",
        body=[
            VarAssign("sum", LiteralExpr(0, "number"), "a0"),
            RepeatStmt(
                times=LiteralExpr(2, "number"),
                body=[
                    VarAssign("k", LiteralExpr(3, "number"), "a1"),
                    WhileStmt(
                        condition=BinaryOp("GT", VarRef("k"), LiteralExpr(0, "number")),
                        body=[
                            IfStmt(
                                condition=BinaryOp(
                                    "NEQ",
                                    BinaryOp("MOD", VarRef("k"), LiteralExpr(2, "number")),
                                    LiteralExpr(0, "number"),
                                ),
                                then_body=[
                                    VarAssign("sum", BinaryOp("ADD", VarRef("sum"), VarRef("k")), "a2")
                                ],
                                else_body=[],
                            ),
                            VarAssign("k", BinaryOp("SUB", VarRef("k"), LiteralExpr(1, "number")), "a3"),
                        ],
                    ),
                ],
            ),
            PrintStmt(VarRef("sum"), "p1"),
        ],
    )
    res = VirtualMachine().run(generate_bytecode(deep_prog))
    assert res.success is True
    # Each repeat adds 3 + 1 = 4, twice -> 8
    assert res.output == ["8"]


# ---------------------------------------------------------------------------
# 5. Parser & FastAPI resilience against malformed / adversarial JSON
# ---------------------------------------------------------------------------


def test_parser_rejects_nan_infinity_and_disabled_blocks_cleanly() -> None:
    ws = _ws(
        [
            {
                "type": "program_start",
                "id": "s1",
                "next": {
                    "block": {
                        "type": "io_print",
                        "id": "disabled_stmt",
                        "enabled": False,
                        "inputs": {"VALUE": {"block": {"type": "literal_string", "id": "ls1", "fields": {"VALUE": "skip"}}}},
                        "next": {
                            "block": {
                                "type": "io_print",
                                "id": "p_nan",
                                "inputs": {
                                    "VALUE": {
                                        "block": {
                                            "type": "literal_number",
                                            "id": "nan_blk",
                                            "fields": {"VALUE": "NaN"},
                                        }
                                    }
                                },
                                "next": {
                                    "block": {
                                        "type": "io_print",
                                        "id": "p_inf",
                                        "inputs": {
                                            "VALUE": {
                                                "block": {
                                                    "type": "literal_number",
                                                    "id": "inf_blk",
                                                    "fields": {"VALUE": "Infinity"},
                                                }
                                            }
                                        },
                                        "next": {
                                            "block": {
                                                "type": "io_print",
                                                "id": "p_dis_expr",
                                                "inputs": {
                                                    "VALUE": {
                                                        "block": {
                                                            "type": "literal_number",
                                                            "id": "dis_expr",
                                                            "enabled": False,
                                                            "fields": {"VALUE": 5},
                                                        }
                                                    }
                                                },
                                            }
                                        },
                                    }
                                },
                            }
                        },
                    }
                },
            }
        ]
    )
    program, diags = parse_workspace(ws)
    assert program is not None
    assert len(program.body) == 3  # disabled_stmt skipped, remaining 3 parsed
    warnings = [d for d in diags if d.severity == "warning"]
    errors = [d for d in diags if d.severity == "error"]
    assert len(warnings) == 1 and warnings[0].block_id == "disabled_stmt"
    assert {e.block_id for e in errors} == {"nan_blk", "inf_blk", "dis_expr"}


def test_parser_breaks_cycles_and_deep_expression_nesting() -> None:
    # Cyclic next pointer
    b1: dict = {"type": "io_print", "id": "cyc1", "inputs": {"VALUE": {"block": {"type": "literal_number", "id": "n1", "fields": {"VALUE": 1}}}}}
    b2: dict = {"type": "io_print", "id": "cyc2", "inputs": {"VALUE": {"block": {"type": "literal_number", "id": "n2", "fields": {"VALUE": 2}}}}, "next": {"block": b1}}
    b1["next"] = {"block": b2}
    ws_cycle = _ws([{"type": "program_start", "id": "s1", "next": {"block": b1}}])
    prog_c, diags_c = parse_workspace(ws_cycle)
    assert prog_c is not None
    assert any("Cyclic" in d.message for d in diags_c)

    # Deeply nested expressions (>220 levels)
    expr: dict = {"type": "literal_boolean", "id": "leaf", "fields": {"VALUE": "TRUE"}}
    for i in range(220):
        expr = {"type": "logic_not", "id": f"not_{i}", "inputs": {"BOOL": {"block": expr}}}
    ws_deep = _ws(
        [
            {
                "type": "program_start",
                "id": "s1",
                "next": {"block": {"type": "io_print", "id": "p1", "inputs": {"VALUE": {"block": expr}}}},
            }
        ]
    )
    prog_d, diags_d = parse_workspace(ws_deep)
    assert prog_d is not None
    assert any("maximum depth" in d.message.lower() for d in diags_d)


def test_api_handles_malformed_payloads_without_500() -> None:
    malformed_workspaces = [
        {},
        {"blocks": None},
        {"blocks": "not_a_dict"},
        {"blocks": {"blocks": "not_a_list"}},
        {"blocks": {"blocks": [None, 42, "str"]}},
        _ws([{"type": "program_start", "id": "s1", "enabled": False}]),
        _ws(
            [
                {
                    "type": "program_start",
                    "id": "s1",
                    "next": {
                        "block": {
                            "type": "var_set",
                            "id": "v1",
                            "fields": "not_a_dict",
                            "inputs": "not_a_dict",
                        }
                    },
                }
            ]
        ),
        _ws(
            [
                {
                    "type": "program_start",
                    "id": "s1",
                    "next": {
                        "block": {
                            "type": "io_print",
                            "id": "p1",
                            "inputs": {
                                "VALUE": {
                                    "block": {
                                        "type": "math_binary",
                                        "id": "bad_op",
                                        "fields": {"OP": "POW"},
                                        "inputs": {
                                            "A": {"block": {"type": "literal_number", "id": "n1", "fields": {"VALUE": 2}}},
                                            "B": {"block": {"type": "literal_number", "id": "n2", "fields": {"VALUE": 3}}},
                                        },
                                    }
                                }
                            },
                        }
                    },
                }
            ]
        ),
    ]

    for ws in malformed_workspaces:
        r_comp = client.post("/api/compile", json={"workspace": ws})
        assert r_comp.status_code == 200
        r_run = client.post("/api/run", json={"workspace": ws})
        assert r_run.status_code == 200


def test_end_to_end_pipeline_with_disabled_start_warns_and_runs_empty() -> None:
    ws = _ws([{"type": "program_start", "id": "s1", "enabled": False}])
    res = compile_and_run(ws)
    assert res["success"] is True
    assert res["execution"]["output"] == []
    assert res["diagnostics"][0]["severity"] == "warning"
