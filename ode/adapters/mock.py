"""Deterministic in-memory mock adapter.

Every evidence record produced here is tagged ``mock: true`` with
``source_type: "mock"``. It must never be presented as real research.
"""

from __future__ import annotations

from typing import Any

from ..engine import constants as C
from ..engine.util import iso, sha256_text, stable_hash
from .base import Adapter, TaskResult


def _mk_evidence(task: dict[str, Any], index: int, excerpt: str, grade: str, claims: list[str], candidate_id: str, round_no: int = 1) -> dict[str, Any]:
    content_hash = sha256_text(f"mock::{task['candidate_id']}::{round_no}::{index}::{excerpt}")
    evidence_id = f"ev_mock_{stable_hash([task['candidate_id'], round_no, index, excerpt], 12)}"
    return {
        "evidence_id": evidence_id,
        "run_id": task["run_id"],
        "candidate_id": candidate_id,
        "source_type": "mock",
        "source_url_or_local_ref": f"mock://{task['candidate_id']}/{task['role']}/{index}",
        "captured_at": iso(),
        "published_at": None,
        "content_hash": content_hash,
        "excerpt": excerpt,
        "claim_ids": claims,
        "collection_method": "mock_adapter_deterministic",
        "access_scope": "mock_only",
        "quality": "low",
        "independence_group": f"mock:{task['candidate_id']}:{index}",
        "limitations": ["MOCK_DATA_NOT_REAL_RESEARCH", "not eligible as real evidence"],
        "signal_grade": grade,
        "grade_rationale": "deterministic mock fixture",
        "dedup_key": f"mock:{task['candidate_id']}:{task['role']}:{round_no}:{index}",
        "mock": True,
    }


class MockAdapter(Adapter):
    name = "mock"
    kind = "mock"
    is_mock = True

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}

    def _scenario(self, task: dict[str, Any], context: dict[str, Any]) -> dict[str, Any] | None:
        """Match an explicit scripted response by task_id or role+call index."""
        script = self.config.get("script") or []
        candidate_id = task["candidate_id"]
        role = task["role"]
        attempt = int(task.get("attempt", 1))
        calls_for_role = context.get("calls_for_role", 0)
        for entry in script:
            if "match_task_id" in entry and entry["match_task_id"] == task["task_id"]:
                return entry
            if (
                entry.get("match_role") == role
                and entry.get("match_candidate_id", candidate_id) == candidate_id
                and entry.get("match_call", calls_for_role) == calls_for_role
                and entry.get("match_attempt", attempt) == attempt
            ):
                return entry
        return None

    def execute(self, task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
        scenario = self._scenario(task, context)
        if scenario is not None:
            spec = scenario.get("result", {})
            payload = dict(spec)
            payload.setdefault("task_id", task["task_id"])
            payload.setdefault("status", C.RESULT_SUCCESS)
            payload.setdefault("findings", [])
            payload.setdefault("evidence_ids", [])
            payload.setdefault("contradictions", [])
            payload.setdefault("gaps", [])
            payload.setdefault("proposed_next_tasks", [])
            payload.setdefault("usage", {"tokens": 10, "cost_usd": 0.0, "wall_seconds": 0.01})
            payload.setdefault("error", None)
            if payload["status"] in {C.RESULT_FAILED, C.RESULT_BLOCKED} and not payload.get("error"):
                payload["error"] = f"mock {payload['status'].lower()}"
            # Allow scenario evidence templates to omit candidate_id/run_id.
            records = []
            for i, rec in enumerate(payload.get("evidence_records") or []):
                item = dict(rec)
                item.setdefault("run_id", task["run_id"])
                item.setdefault("candidate_id", task["candidate_id"])
                if item.get("mock", True):
                    # Scripted mock fixtures may omit optional/defaulted fields; fill
                    # only mock defaults so schema validation still catches omissions
                    # like excerpt/content_hash in real submissions.
                    item.setdefault("published_at", None)
                    item.setdefault("claim_ids", [])
                    item.setdefault("collection_method", "mock_adapter_scripted")
                    item.setdefault("access_scope", "mock_only")
                    item.setdefault("quality", "low")
                    item.setdefault("independence_group", f"mock:{task['candidate_id']}:{i}")
                    item.setdefault("limitations", ["MOCK_DATA_NOT_REAL_RESEARCH"])
                    item.setdefault("signal_grade", C.GRADE_NONE)
                    item.setdefault("grade_rationale", "deterministic mock fixture")
                    item.setdefault("source_type", "mock")
                    item.setdefault("mock", True)
                    item.setdefault("dedup_key", f"mock:{task['candidate_id']}:{task['role']}:{i}")
                    item.setdefault("evidence_id", f"ev_mock_{stable_hash([task['candidate_id'], task['role'], i], 12)}")
                records.append(item)
            payload["evidence_records"] = records
            return TaskResult(
                task_id=task["task_id"],
                status=payload["status"],
                findings=payload.get("findings", []),
                evidence_ids=payload.get("evidence_ids", []),
                contradictions=payload.get("contradictions", []),
                gaps=payload.get("gaps", []),
                proposed_next_tasks=payload.get("proposed_next_tasks", []),
                usage=payload.get("usage", {}),
                error=payload.get("error"),
                verdict=payload.get("verdict"),
                review_notes=payload.get("review_notes", []),
                economics=payload.get("economics"),
                hard_block=payload.get("hard_block"),
                hard_block_reason=payload.get("hard_block_reason"),
                evidence_records=records,
            )

        return self._default_role_result(task, context)

    def _default_role_result(self, task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
        role = task["role"]
        candidate_id = task["candidate_id"]
        attempt = int(task.get("attempt", 1))
        round_no = int(context.get("round", 1))

        if role == C.ROLE_COLLECTOR:
            problem_count = 6 if round_no == 1 else 2
            paid_count = 2 if round_no == 1 else 1
            records = []
            findings = []
            for index in range(problem_count):
                excerpt = f"[MOCK] 用户求助：{candidate_id}问题反复出现，不知道怎么办（样本{index + 1}）"
                rec = _mk_evidence(task, index, excerpt, C.GRADE_D, ["problem"], candidate_id, round_no)
                records.append(rec)
            for index in range(paid_count):
                excerpt = f"[MOCK] 用户反馈：找不到可用的{candidate_id}诊断工具，愿意为可核实结果付费（付费样本{index + 1}）"
                rec = _mk_evidence(task, problem_count + index, excerpt, C.GRADE_B, ["paid"], candidate_id, round_no)
                records.append(rec)
            findings.append({
                "kind": C.FINDING_FACT,
                "claim": f"[MOCK] collected {problem_count} synthetic problem reports and {paid_count} synthetic paid signals for {candidate_id}",
                "evidence_ids": [r["evidence_id"] for r in records],
                "confidence": "medium",
            })
            findings.append({
                "kind": C.FINDING_UNKNOWN,
                "claim": f"[MOCK] real payment willingness / actual usage for {candidate_id} is unknown (mock)",
                "confidence": "low",
            })
            proposals = []
            if round_no < 2:
                proposals.append({
                    "role": C.ROLE_MARKET,
                    "objective": f"[MOCK follow-up] verify paid competitors and pricing for {candidate_id}",
                    "questions": [f"Are there existing paid products for {candidate_id}?", "What do users pay today?"],
                    "reason": "collector results need commercial validation (dynamic follow-up from result)",
                    "evidence_refs": [r["evidence_id"] for r in records[:2]],
                })
            return TaskResult(
                task_id=task["task_id"],
                status=C.RESULT_SUCCESS,
                findings=findings,
                evidence_ids=[r["evidence_id"] for r in records],
                contradictions=[],
                gaps=[] if problem_count >= 5 else ["insufficient_distinct_problems"],
                proposed_next_tasks=proposals,
                usage={"tokens": 120, "cost_usd": 0.001, "wall_seconds": 0.02},
                error=None,
                evidence_records=records,
            )

        if role == C.ROLE_ANALYST:
            records = []
            findings = []
            for index in range(3):
                rec = _mk_evidence(
                    task, 100 + index,
                    f"[MOCK] 聚类样本 {index + 1}：{candidate_id} 的高频问题为流程不透明、缺少可核对数据",
                    C.GRADE_D, ["problem", "analyst"], candidate_id,
                )
                records.append(rec)
            findings.append({
                "kind": C.FINDING_INFERENCE,
                "claim": f"[MOCK] {candidate_id} problems cluster into 2 themes (mock inference, not verified)",
                "evidence_ids": [rec["evidence_id"] for rec in records],
                "confidence": "low",
            })
            findings.append({
                "kind": C.FINDING_UNKNOWN,
                "claim": "[MOCK] independent author count unknown in mock dataset",
                "confidence": "low",
            })
            return TaskResult(
                task_id=task["task_id"],
                status=C.RESULT_SUCCESS,
                findings=findings,
                evidence_ids=[r["evidence_id"] for r in records],
                contradictions=[],
                gaps=[],
                proposed_next_tasks=[],
                usage={"tokens": 90, "cost_usd": 0.0008, "wall_seconds": 0.02},
                error=None,
                evidence_records=records,
            )

        if role == C.ROLE_MARKET:
            records = []
            for index in range(2):
                rec = _mk_evidence(
                    task, 200 + index,
                    f"[MOCK] 市面已有 {candidate_id} 竞品，公开报价 ¥{99 * (index + 2)}/月；无已购凭证",
                    C.GRADE_NONE, ["market", "pricing", "counter"], candidate_id,
                )
                records.append(rec)
            return TaskResult(
                task_id=task["task_id"],
                status=C.RESULT_PARTIAL,
                findings=[
                    {
                        "kind": C.FINDING_FACT,
                        "claim": f"[MOCK] existing paid alternatives exist for {candidate_id} (synthetic fixtures)",
                        "evidence_ids": [r["evidence_id"] for r in records],
                        "confidence": "medium",
                    },
                    {
                        "kind": C.FINDING_UNKNOWN,
                        "claim": "[MOCK] whether users actually pay for this specific product is unknown",
                        "confidence": "low",
                    },
                ],
                evidence_ids=[r["evidence_id"] for r in records],
                contradictions=[f"[MOCK] no direct purchase evidence found for {candidate_id}"],
                gaps=["no_direct_ab_purchase_evidence"],
                proposed_next_tasks=[{
                    "role": C.ROLE_REVIEWER,
                    "objective": f"[MOCK challenge] challenge paid-demand claim for {candidate_id}",
                    "questions": ["Do A/B signals map to this product?", "Are existing tools sufficient?"],
                    "reason": "market result shows no direct paid evidence; independent challenge required",
                    "evidence_refs": [r["evidence_id"] for r in records],
                }],
                usage={"tokens": 110, "cost_usd": 0.001, "wall_seconds": 0.02},
                error=None,
                evidence_records=records,
            )

        if role == C.ROLE_TECHNICAL:
            records = [
                _mk_evidence(
                    task, 300,
                    f"[MOCK] {candidate_id} 所需核心字段仅可在授权后台导出；公开接口无此字段",
                    C.GRADE_NONE, ["technical", "counter"], candidate_id,
                ),
                _mk_evidence(
                    task, 301,
                    f"[MOCK] {candidate_id} 可基于授权导出做只读诊断；估算定价 ¥99/月，可变成本 ¥19/客户",
                    C.GRADE_NONE, ["technical", "economics", "pricing"], candidate_id,
                ),
            ]
            return TaskResult(
                task_id=task["task_id"],
                status=C.RESULT_SUCCESS,
                findings=[
                    {
                        "kind": C.FINDING_FACT,
                        "claim": f"[MOCK] core data field availability requires authorized export for {candidate_id} (synthetic fixture)",
                        "evidence_ids": [records[0]["evidence_id"]],
                        "confidence": "medium",
                    },
                    {
                        "kind": C.FINDING_INFERENCE,
                        "claim": "[MOCK] unauthenticated public scraping cannot reliably obtain core metrics",
                        "confidence": "low",
                    },
                ],
                evidence_ids=[r["evidence_id"] for r in records],
                gaps=[],
                usage={"tokens": 70, "cost_usd": 0.0005, "wall_seconds": 0.01},
                error=None,
                economics={
                    "price": 99.0,
                    "variable_cost": 19.0,
                    "fixed_cost": 5000.0,
                    "assumptions": ["MOCK estimate only; not verified pricing or profitability"],
                },
                evidence_records=records,
            )

        if role == C.ROLE_REVIEWER:
            counts = context.get("counts") or {}
            ab_signals = int(counts.get("ab_signals", context.get("ab_signals", 0)))
            if ab_signals < 2:
                verdict = C.VERDICT_VETO
                reason = f"[MOCK challenge] only {ab_signals} A/B paid signals (<2); paid-demand claim unsupported"
            else:
                verdict = C.VERDICT_PASS
                reason = f"[MOCK review] {ab_signals} A/B paid signals and counterexamples sampled"
            rec = _mk_evidence(
                task, 400,
                f"[MOCK reviewer] {reason}",
                C.GRADE_NONE, ["review", "counter"], candidate_id,
            )
            return TaskResult(
                task_id=task["task_id"],
                status=C.RESULT_SUCCESS,
                findings=[{
                    "kind": C.FINDING_INFERENCE,
                    "claim": reason,
                    "evidence_ids": [rec["evidence_id"]],
                    "confidence": "medium",
                }],
                evidence_ids=[rec["evidence_id"]],
                contradictions=[reason] if verdict == C.VERDICT_VETO else [],
                gaps=["ab_signals_below_threshold"] if verdict == C.VERDICT_VETO else [],
                proposed_next_tasks=[],
                usage={"tokens": 60, "cost_usd": 0.0004, "wall_seconds": 0.01},
                error=None,
                verdict=verdict,
                review_notes=[reason],
                evidence_records=[rec],
            )

        return blocked_result(task, f"unsupported role in mock adapter: {role}")

