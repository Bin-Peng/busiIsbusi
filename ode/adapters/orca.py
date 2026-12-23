"""Real Orca CLI adapter: read-only capability probe, explicit BLOCKED execution."""

from __future__ import annotations

import os
import shutil
import subprocess
from typing import Any

from ..engine import constants as C
from .base import Adapter, TaskResult, blocked_result


class OrcaAdapter(Adapter):
    """Probes the locally installed Orca CLI (read-only).

    There is no verified contract for a dispatched worker to spawn sub-workers,
    receive callbacks, or resume provider sessions from inside an orchestration
    worker. Unless the deployment explicitly enables an execution command and
    confirms that contract, ``execute`` returns BLOCKED instead of pretending
    to have dispatched work.
    """

    name = "orca"
    kind = "orca"
    is_mock = False

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}
        self.cli = self.config.get("cli") or os.environ.get("ORCA_CLI_COMMAND") or "orca"

    def _run(self, args: list[str], timeout: int = 10) -> dict[str, Any]:
        executable = shutil.which(self.cli)
        if not executable:
            return {"available": False, "error": f"orca CLI not found: {self.cli}"}
        try:
            proc = subprocess.run(
                [executable, *args], capture_output=True, text=True, timeout=timeout, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"available": False, "error": str(exc)}
        return {
            "available": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "").strip()[:400],
            "stderr": (proc.stderr or "").strip()[:400],
        }

    def probe(self) -> dict[str, Any]:
        version = self._run(["--version"])
        orchestration = self._run(["orchestration", "--help"])
        help_text = orchestration.get("stdout", "")
        commands = []
        for name in ["worker-start", "task-update", "send", "check", "gate-create"]:
            if name in help_text:
                commands.append(name)
        return {
            "adapter": self.name,
            "available": bool(version.get("available") and orchestration.get("available")),
            "version": version.get("stdout") if version.get("available") else None,
            "orchestration_help_available": bool(orchestration.get("available")),
            "detected_commands": commands,
            "can_dispatch_subworker_from_worker": False,
            "callback_contract_verified": False,
            "session_resume_contract_verified": False,
            "note": "Read-only probe only; real dispatch is intentionally blocked and never auto-spawns workers.",
            "errors": [e for e in [version.get("error"), orchestration.get("error")] if e],
        }

    def execute(self, task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
        if not self.config.get("allow_execute", False):
            reason = (
                "Orca adapter execution is BLOCKED: real Orca worker dispatch/callback/session-resume interface "
                "is unverified in this environment; read-only probe only, no sub-worker was started"
            )
            return blocked_result(task, reason, gaps=["orca_execution_interface_unverified"])
        # Even if allow_execute is set, no verified command template exists; fail closed.
        reason = (
            "Orca adapter execution is BLOCKED: no verified worker dispatch command, result callback, "
            "or operation-idempotency contract is available to this process"
        )
        return blocked_result(task, reason, gaps=["orca_execution_interface_unverified"])

