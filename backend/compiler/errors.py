"""Compiler and VM diagnostic structures."""

from dataclasses import dataclass
from typing import Literal

Severity = Literal["error", "warning"]
Stage = Literal["parser", "semantic", "codegen", "runtime"]


@dataclass(frozen=True)
class Diagnostic:
    """Represents a compiler or runtime diagnostic tied to an optional Blockly block ID."""

    severity: Severity
    stage: Stage
    message: str
    block_id: str | None = None

    def to_dict(self) -> dict:
        """Serialize diagnostic into a JSON-compatible dict."""
        return {
            "severity": self.severity,
            "stage": self.stage,
            "message": self.message,
            "block_id": self.block_id,
        }
