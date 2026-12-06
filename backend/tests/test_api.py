"""Tests for FastAPI endpoints and end-to-end pipeline."""

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def _sample_workspace() -> dict:
    return {
        "blocks": {
            "languageVersion": 0,
            "blocks": [
                {
                    "type": "program_start",
                    "id": "start_1",
                    "next": {
                        "block": {
                            "type": "var_set",
                            "id": "set_x",
                            "fields": {"NAME": "x"},
                            "inputs": {
                                "VALUE": {
                                    "block": {
                                        "type": "math_binary",
                                        "id": "add_1",
                                        "fields": {"OP": "ADD"},
                                        "inputs": {
                                            "A": {
                                                "shadow": {
                                                    "type": "literal_number",
                                                    "id": "n1",
                                                    "fields": {"VALUE": 4},
                                                }
                                            },
                                            "B": {
                                                "shadow": {
                                                    "type": "literal_number",
                                                    "id": "n2",
                                                    "fields": {"VALUE": 6},
                                                }
                                            },
                                        },
                                    }
                                }
                            },
                            "next": {
                                "block": {
                                    "type": "io_print",
                                    "id": "print_x",
                                    "inputs": {
                                        "VALUE": {
                                            "block": {
                                                "type": "var_get",
                                                "id": "get_x",
                                                "fields": {"NAME": "x"},
                                            }
                                        }
                                    },
                                }
                            },
                        }
                    },
                }
            ],
        }
    }


def test_health_endpoint() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_compile_endpoint_returns_ast_symbols_and_bytecode() -> None:
    resp = client.post("/api/compile", json={"workspace": _sample_workspace()})
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["diagnostics"] == []
    assert data["ast"]["node"] == "Program"
    assert data["symbols"][0]["name"] == "x"
    assert data["symbols"][0]["var_type"] == "number"
    assert "PUSH_CONST" in data["bytecode"]["disassembly"]


def test_run_endpoint_executes_bytecode() -> None:
    resp = client.post("/api/run", json={"workspace": _sample_workspace()})
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["execution"]["output"] == ["10"]
    assert data["execution"]["final_variables"] == {"x": 10}


def test_run_endpoint_reports_semantic_error_without_executing() -> None:
    bad_ws = {
        "blocks": {
            "languageVersion": 0,
            "blocks": [
                {
                    "type": "program_start",
                    "id": "start_1",
                    "next": {
                        "block": {
                            "type": "io_print",
                            "id": "print_bad",
                            "inputs": {
                                "VALUE": {
                                    "block": {
                                        "type": "math_binary",
                                        "id": "bad_add",
                                        "fields": {"OP": "ADD"},
                                        "inputs": {
                                            "A": {
                                                "block": {
                                                    "type": "literal_number",
                                                    "id": "n1",
                                                    "fields": {"VALUE": 10},
                                                }
                                            },
                                            "B": {
                                                "block": {
                                                    "type": "literal_string",
                                                    "id": "s1",
                                                    "fields": {"VALUE": "hello"},
                                                }
                                            },
                                        },
                                    }
                                }
                            },
                        }
                    },
                }
            ],
        }
    }
    resp = client.post("/api/run", json={"workspace": bad_ws})
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is False
    assert data["bytecode"] is None
    assert data["execution"] is None
    assert data["diagnostics"][0]["stage"] == "semantic"
    assert data["diagnostics"][0]["block_id"] == "bad_add"
