# Visual Block-to-Bytecode Compiler & Stack VM

A Scratch-like visual programming environment and multi-stage compiler built with a **Python / FastAPI** compiler & stack-VM backend and a **React / TypeScript / Blockly** frontend with a live AST, bytecode, and execution inspector.

---

## Compiler Pipeline

```text
Blockly JSON Workspace
   │
   ▼  compiler/blockly_parser.py
Abstract Syntax Tree (compiler/ast_nodes.py)
   │
   ▼  compiler/semantic.py
Semantic Analysis (types, scopes, diagnostics)
   │
   ▼  compiler/codegen.py & compiler/bytecode.py
Stack Bytecode Instructions
   │
   ▼  compiler/vm.py
Step-Bounded Stack Virtual Machine (configurable max_steps)
```

---

## Project Structure

- `backend/compiler/` — Blockly JSON parser, AST nodes, semantic analyzer, bytecode instruction set, code generator, pipeline orchestrator, and step-bounded stack VM.
- `backend/api/main.py` — FastAPI server exposing `GET /api/health`, `POST /api/compile`, and `POST /api/run`.
- `backend/tests/` — Automated `pytest` suites (`test_api.py`, `test_blockly_parser.py`, `test_codegen_vm.py`, `test_edge_cases.py`, `test_examples.py`, `test_semantic.py`).
- `frontend/` — Vite + React + TypeScript + Blockly workspace (`BlocklyWorkspace.tsx`, `InspectorPanel.tsx`, custom blocks/toolbox/examples).

---

## Running Locally

### 1. Backend (FastAPI + pytest)
```bash
cd backend
python -m venv .venv
# Activate venv, then:
pip install -e ".[dev]"
pytest -v
uvicorn api.main:app --reload
```

### 2. Frontend (Vite + React)
```bash
cd frontend
npm install
npm run dev
```
