"""Shared test fixtures for ODE tests."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from typing import Any

from ode.engine import config as cfg
from ode.engine import constants as C
from ode.engine.orchestrator import Orchestrator


def make_workspace() -> str:
    return tempfile.mkdtemp(prefix="ode-test-")


def init_mock_run(
    workspace: str,
    run_id: str = "test-run",
    *,
    overrides: dict[str, Any] | None = None,
    import_data: bool = False,
    budget: dict[str, Any] | None = None,
) -> Orchestrator:
    orch = Orchestrator.init_run(
        run_id=run_id,
        domain="xhs-default",
        workspace=workspace,
        overrides=overrides or {},
        import_data=import_data,
        budget=budget,
    )
    orch.create_candidates(run_id)
    return orch


def base_result(task_id: str, **overrides: Any) -> dict[str, Any]:
    payload = {
        "task_id": task_id,
        "status": C.RESULT_SUCCESS,
        "findings": [{"kind": C.FINDING_FACT, "claim": "test finding", "confidence": "medium"}],
        "evidence_ids": [],
        "contradictions": [],
        "gaps": [],
        "proposed_next_tasks": [],
        "usage": {"tokens": 10, "cost_usd": 0.001, "wall_seconds": 0.01},
        "error": None,
    }
    payload.update(overrides)
    return payload


def base_evidence(evidence_id: str = "ev_12345678", **overrides: Any) -> dict[str, Any]:
    record = {
        "evidence_id": evidence_id,
        "run_id": overrides.pop("run_id", "test-run"),
        "candidate_id": "C1",
        "source_type": "xiaohongshu_note",
        "source_url_or_local_ref": f"https://www.xiaohongshu.com/explore/{evidence_id}",
        "captured_at": "2026-12-23T10:00:00+08:00",
        "published_at": None,
        "content_hash": "a" * 64,
        "excerpt": "用户求助：关键词怎么诊断？",
        "claim_ids": ["problem"],
        "collection_method": "test_fixture",
        "access_scope": "read_only",
        "quality": "medium",
        "independence_group": "xiaohongshu",
        "limitations": [],
        "signal_grade": "D",
        "grade_rationale": "test",
        "dedup_key": f"test:{evidence_id}",
        "mock": True,
    }
    record.update(overrides)
    return record


def passing_mock_script(candidate_id: str = "C1") -> list[dict[str, Any]]:
    """Scripted responses for one candidate so all gates pass (mock only)."""
    evidence = []
    for i in range(1, 7):
        evidence.append({
            "source_type": "mock", "source_url_or_local_ref": f"mock://{candidate_id}/problem/{i}",
            "captured_at": "2026-12-23T00:00:00+00:00", "published_at": None,
            "content_hash": f"{i:064x}", "excerpt": f"[MOCK] 用户求助：{candidate_id} 问题 {i} 怎么办",
            "claim_ids": ["problem"], "collection_method": "mock", "access_scope": "mock_only",
            "quality": "low", "independence_group": f"mock:{candidate_id}:p{i}",
            "limitations": ["MOCK"], "signal_grade": "D", "grade_rationale": "mock",
            "dedup_key": f"mock:{candidate_id}:problem:{i}", "mock": True,
        })
    for i in range(1, 4):
        evidence.append({
            "source_type": "mock", "source_url_or_local_ref": f"mock://{candidate_id}/paid/{i}",
            "captured_at": "2026-12-23T00:00:00+00:00", "published_at": None,
            "content_hash": f"{100 + i:064x}", "excerpt": f"[MOCK] 已付费购买 {candidate_id} 服务（{i}）",
            "claim_ids": ["paid"], "collection_method": "mock", "access_scope": "mock_only",
            "quality": "low", "independence_group": f"mock:{candidate_id}:a{i}",
            "limitations": ["MOCK"], "signal_grade": "A", "grade_rationale": "mock",
            "dedup_key": f"mock:{candidate_id}:paid:{i}", "mock": True,
        })
    return [
        {
            "match_role": C.ROLE_COLLECTOR, "match_candidate_id": candidate_id, "match_call": 0,
            "result": {
                "status": C.RESULT_SUCCESS,
                "findings": [{"kind": "FACT", "claim": "[MOCK] 6 problems + 3 paid signals"}],
                "evidence_ids": [], "contradictions": [], "gaps": [], "proposed_next_tasks": [],
                "usage": {"tokens": 10, "cost_usd": 0.001, "wall_seconds": 0.01},
                "evidence_records": evidence,
            },
        },
        {
            "match_role": C.ROLE_REVIEWER, "match_candidate_id": candidate_id, "match_call": 0,
            "result": {
                "status": C.RESULT_SUCCESS,
                "findings": [{"kind": "INFERENCE", "claim": "[MOCK] reviewer pass"}],
                "evidence_ids": [], "contradictions": [], "gaps": [], "proposed_next_tasks": [],
                "usage": {"tokens": 10, "cost_usd": 0.001, "wall_seconds": 0.01},
                "verdict": "PASS", "review_notes": ["[MOCK] all checks passed"],
                "evidence_records": [{
                    "source_type": "mock", "source_url_or_local_ref": f"mock://{candidate_id}/review",
                    "captured_at": "2026-12-23T00:00:00+00:00", "published_at": None,
                    "content_hash": "f" * 64, "excerpt": "[MOCK] reviewer pass",
                    "claim_ids": ["review"], "collection_method": "mock", "access_scope": "mock_only",
                    "quality": "low", "independence_group": f"mock:{candidate_id}:review",
                    "limitations": ["MOCK"], "signal_grade": "NONE", "grade_rationale": "mock",
                    "dedup_key": f"mock:{candidate_id}:review", "mock": True,
                }],
            },
        },
    ]


class TempWorkspaceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.workspace = make_workspace()

    def tearDown(self) -> None:
        # We intentionally do not delete temp dirs on failure for inspection; cleanup is best-effort.
        import shutil
        shutil.rmtree(self.workspace, ignore_errors=True)

