"""FastAPI HTTP API exposing the visual compiler pipeline."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from compiler.pipeline import compile_and_run, compile_blocks

app = FastAPI(
    title="Visual Compiler API",
    version="0.1.0",
    description="Compiler pipeline (AST, semantic analysis, bytecode codegen, stack VM) for Blockly workspaces.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class WorkspaceRequest(BaseModel):
    workspace: dict[str, Any] = Field(..., description="Blockly JSON workspace serialization")
    max_steps: int = Field(default=100_000, ge=1, le=1_000_000)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/compile")
def compile_endpoint(payload: WorkspaceRequest) -> dict[str, Any]:
    return compile_blocks(payload.workspace)


@app.post("/api/run")
def run_endpoint(payload: WorkspaceRequest) -> dict[str, Any]:
    return compile_and_run(payload.workspace, max_steps=payload.max_steps)
