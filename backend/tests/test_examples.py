"""End-to-end verification of all built-in frontend Blockly example programs."""

import json
import subprocess
from pathlib import Path

from compiler.pipeline import compile_and_run

EXAMPLES_TS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "blockly" / "examples.ts"


def _load_frontend_examples() -> dict[str, dict]:
    script = (
        f"import {{ EXAMPLE_PROGRAMS }} from {json.dumps(str(EXAMPLES_TS))}; "
        "process.stdout.write(JSON.stringify(EXAMPLE_PROGRAMS));"
    )
    proc = subprocess.run(
        ["node", "--no-warnings", "--experimental-strip-types", "--input-type=module", "-e", script],
        check=True,
        capture_output=True,
        text=True,
    )
    items = json.loads(proc.stdout)
    return {item["id"]: item for item in items}


def test_all_builtin_examples_compile_and_execute_as_expected() -> None:
    examples = _load_frontend_examples()
    assert set(examples.keys()) == {
        "hello_math",
        "countdown",
        "fibonacci",
        "even_odd",
        "type_error_demo",
    }

    res_hello = compile_and_run(examples["hello_math"]["workspace"])
    assert res_hello["success"] is True
    assert res_hello["execution"]["output"] == ["Hello, Compiler!", "42"]

    res_cd = compile_and_run(examples["countdown"]["workspace"])
    assert res_cd["success"] is True
    assert res_cd["execution"]["output"] == ["5", "4", "3", "2", "1", "Liftoff!"]

    res_fib = compile_and_run(examples["fibonacci"]["workspace"])
    assert res_fib["success"] is True
    assert res_fib["execution"]["output"] == ["0", "1", "1", "2", "3", "5", "8", "13"]

    res_eo = compile_and_run(examples["even_odd"]["workspace"])
    assert res_eo["success"] is True
    assert res_eo["execution"]["output"] == ["odd", "even", "odd", "even"]

    res_err = compile_and_run(examples["type_error_demo"]["workspace"])
    assert res_err["success"] is False
    assert res_err["execution"] is None
    assert len(res_err["diagnostics"]) == 1
    assert res_err["diagnostics"][0]["stage"] == "semantic"
    assert res_err["diagnostics"][0]["block_id"] == "bad_add_block"
