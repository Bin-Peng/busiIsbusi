"""Harness adapter placeholder: explicit BLOCKED until an execution contract exists."""

from __future__ import annotations

import shutil
from typing import Any

from .base import Adapter, TaskResult, blocked_result


class HarnessAdapter(Adapter):
    name = "harness"
    kind = "harness"
    is_mock = False

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}

    def probe(self) -> dict[str, Any]:
        candidates = ["codex", "pi", "claude"]
        found = {name: bool(shutil.which(name)) for name in candidates}
        return {
            "adapter": self.name,
            "available": False,
            "binaries_detected": found,
            "execution_contract_verified": False,
            "note": "Binary presence is not an execution interface; Harness execution remains BLOCKED.",
        }

    def execute(self, task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
        reason = (
            "Harness adapter execution is BLOCKED: no task protocol, callback or session-resume interface "
            "has been verified; no subprocess was started"
        )
        return blocked_result(task, reason, gaps=["harness_execution_interface_unverified"])

