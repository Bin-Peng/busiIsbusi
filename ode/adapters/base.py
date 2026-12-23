"""Adapter protocol and result container."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any

from ..engine import constants as C


@dataclass
class TaskResult:
    task_id: str
    status: str
    findings: list[dict[str, Any]] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    contradictions: list[str] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    proposed_next_tasks: list[dict[str, Any]] = field(default_factory=list)
    usage: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    verdict: str | None = None
    review_notes: list[str] = field(default_factory=list)
    economics: dict[str, Any] | None = None
    hard_block: bool | None = None
    hard_block_reason: str | None = None
    evidence_records: list[dict[str, Any]] = field(default_factory=list)

    def to_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "task_id": self.task_id,
            "status": self.status,
            "findings": self.findings,
            "evidence_ids": self.evidence_ids,
            "contradictions": self.contradictions,
            "gaps": self.gaps,
            "proposed_next_tasks": self.proposed_next_tasks,
            "usage": self.usage,
            "error": self.error,
        }
        if self.verdict is not None:
            payload["verdict"] = self.verdict
        if self.review_notes:
            payload["review_notes"] = self.review_notes
        if self.economics is not None:
            payload["economics"] = self.economics
        if self.hard_block is not None:
            payload["hard_block"] = self.hard_block
        if self.hard_block_reason:
            payload["hard_block_reason"] = self.hard_block_reason
        if self.evidence_records:
            payload["evidence_records"] = self.evidence_records
        return payload


class Adapter(abc.ABC):
    """Base execution adapter. Implementations must never perform external writes."""

    name: str = "base"
    kind: str = "base"
    is_mock: bool = False

    def probe(self) -> dict[str, Any]:
        return {"adapter": self.name, "available": True, "details": {}}

    @abc.abstractmethod
    def execute(self, task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
        raise NotImplementedError


def blocked_result(task: dict[str, Any], reason: str, *, gaps: list[str] | None = None) -> TaskResult:
    return TaskResult(
        task_id=task["task_id"],
        status=C.RESULT_BLOCKED,
        findings=[{"kind": C.FINDING_UNKNOWN, "claim": f"BLOCKED: {reason}"}],
        gaps=(gaps or []) + [reason],
        error=reason,
        usage={"tokens": 0, "cost_usd": 0.0, "wall_seconds": 0.0},
    )

