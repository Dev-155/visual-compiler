"""Tests for Blockly JSON -> AST parser."""

from compiler.ast_nodes import (
    BinaryOp,
    IfStmt,
    LiteralExpr,
    MissingExpr,
    PrintStmt,
    RepeatStmt,
    UnaryOp,
    VarAssign,
    VarRef,
    WhileStmt,
)
from compiler.blockly_parser import parse_workspace


def _make_workspace(top_blocks: list[dict]) -> dict:
    return {"blocks": {"languageVersion": 0, "blocks": top_blocks}}


def test_missing_program_start_returns_error() -> None:
    ws = _make_workspace(
        [
            {
                "type": "io_print",
                "id": "b1",
                "inputs": {
                    "VALUE": {"block": {"type": "literal_string", "id": "b2", "fields": {"VALUE": "hi"}}}
                },
            }
        ]
    )
    program, diags = parse_workspace(ws)
    assert program is None
    assert len(diags) == 1
    assert diags[0].severity == "error"
    assert diags[0].stage == "parser"


def test_multiple_starts_and_orphan_blocks_emit_warnings() -> None:
    ws = _make_workspace(
        [
            {"type": "program_start", "id": "start1"},
            {"type": "program_start", "id": "start2"},
            {"type": "io_print", "id": "orphan1"},
        ]
    )
    program, diags = parse_workspace(ws)
    assert program is not None
    assert program.block_id == "start1"
    warnings = [d for d in diags if d.severity == "warning"]
    assert {w.block_id for w in warnings} == {"start2", "orphan1"}


def test_shadow_blocks_and_nested_control_flow() -> None:
    ws = _make_workspace(
        [
            {
                "type": "program_start",
                "id": "s1",
                "next": {
                    "block": {
                        "type": "var_set",
                        "id": "v1",
                        "fields": {"NAME": "x"},
                        "inputs": {
                            "VALUE": {
                                "shadow": {
                                    "type": "literal_number",
                                    "id": "lit1",
                                    "fields": {"VALUE": 5},
                                }
                            }
                        },
                        "next": {
                            "block": {
                                "type": "control_if_else",
                                "id": "if1",
                                "inputs": {
                                    "COND": {
                                        "block": {
                                            "type": "logic_not",
                                            "id": "not1",
                                            "inputs": {
                                                "BOOL": {
                                                    "block": {
                                                        "type": "literal_boolean",
                                                        "id": "bool1",
                                                        "fields": {"VALUE": "FALSE"},
                                                    }
                                                }
                                            },
                                        }
                                    },
                                    "DO": {
                                        "block": {
                                            "type": "control_repeat",
                                            "id": "rep1",
                                            "inputs": {
                                                "TIMES": {
                                                    "shadow": {
                                                        "type": "literal_number",
                                                        "id": "lit2",
                                                        "fields": {"VALUE": 2},
                                                    }
                                                },
                                                "DO": {
                                                    "block": {
                                                        "type": "io_print",
                                                        "id": "pr1",
                                                        "inputs": {
                                                            "VALUE": {
                                                                "block": {
                                                                    "type": "var_get",
                                                                    "id": "vg1",
                                                                    "fields": {"NAME": "x"},
                                                                }
                                                            }
                                                        },
                                                    }
                                                },
                                            },
                                        }
                                    },
                                    "ELSE": {
                                        "block": {
                                            "type": "control_while",
                                            "id": "wh1",
                                            "inputs": {
                                                "COND": {
                                                    "block": {
                                                        "type": "compare_binary",
                                                        "id": "cmp1",
                                                        "fields": {"OP": "GT"},
                                                        "inputs": {
                                                            "A": {
                                                                "block": {
                                                                    "type": "var_get",
                                                                    "id": "vg2",
                                                                    "fields": {"NAME": "x"},
                                                                }
                                                            },
                                                            "B": {
                                                                "shadow": {
                                                                    "type": "literal_number",
                                                                    "id": "lit3",
                                                                    "fields": {"VALUE": 0},
                                                                }
                                                            },
                                                        },
                                                    }
                                                }
                                            },
                                        }
                                    },
                                },
                            }
                        },
                    }
                },
            }
        ]
    )
    program, diags = parse_workspace(ws)
    assert diags == []
    assert program is not None
    assert len(program.body) == 2

    assign = program.body[0]
    assert isinstance(assign, VarAssign)
    assert assign.name == "x"
    assert isinstance(assign.value, LiteralExpr)
    assert assign.value.value == 5

    if_stmt = program.body[1]
    assert isinstance(if_stmt, IfStmt)
    assert isinstance(if_stmt.condition, UnaryOp)
    assert isinstance(if_stmt.then_body[0], RepeatStmt)
    rep = if_stmt.then_body[0]
    assert isinstance(rep.body[0], PrintStmt)
    assert isinstance(rep.body[0].value, VarRef)
    assert isinstance(if_stmt.else_body[0], WhileStmt)
    assert isinstance(if_stmt.else_body[0].condition, BinaryOp)


def test_missing_input_recovery_collects_all_errors() -> None:
    ws = _make_workspace(
        [
            {
                "type": "program_start",
                "id": "s1",
                "next": {
                    "block": {
                        "type": "io_print",
                        "id": "p1",
                        "next": {
                            "block": {
                                "type": "var_set",
                                "id": "v1",
                                "fields": {"NAME": "y"},
                            }
                        },
                    }
                },
            }
        ]
    )
    program, diags = parse_workspace(ws)
    assert program is not None
    assert len(diags) == 2
    assert {d.block_id for d in diags} == {"p1", "v1"}
    assert isinstance(program.body[0], PrintStmt)
    assert isinstance(program.body[0].value, MissingExpr)
    assert isinstance(program.body[1], VarAssign)
    assert isinstance(program.body[1].value, MissingExpr)
