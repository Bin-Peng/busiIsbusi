"""Local real-data adapter: deterministic read-only analysis of imported snapshots.

This adapter never touches the network. It reads normalized records archived
from user-supplied files and archived reports, extracts candidate-relevant
excerpts as evidence, and labels secondary report content as not independently
verified. It does not fabricate evidence.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from ..engine import constants as C
from ..engine.evidence import classify_signal_grade
from ..engine.util import (
    detect_prompt_injection,
    normalize_text,
    sanitize_external_text,
    sha256_text,
    stable_hash,
)
from .base import Adapter, TaskResult


QUESTION_RE = re.compile(r"[?？]|怎么|为什么|为啥|吗|求助|如何|能不能|有没有|求推荐|求分享|咋|救|不懂|请问|是不是|怎么办|太难|不会")
NEGATIVE_RE = re.compile(r"淘汰|暂缓|没有验证|不成立|不足|0/|风险|不可得|无法|限制|需授权|白名单|失败|替代|不开发|暂不|不能|难以|投诉|差评|门槛|复杂|不确认")
ECON_RE = re.compile(r"¥|￥|价格|报价|定价|成本|收入|盈利|月费|年费|元/|费用")


def _kw_match(text: str, keywords: list[str]) -> list[str]:
    text = text or ""
    return [kw for kw in keywords if kw and kw in text]


def _read_report_texts(sources_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for report in sources_cfg.get("report_archives", []):
        path = os.path.abspath(os.path.expanduser(report["path"]))
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        out.append({
            "id": report["id"],
            "path": path,
            "text": text,
            "captured_at": report.get("captured_at") or "1970-01-01T00:00:00+00:00",
        })
    return out


def _report_lines(report: dict[str, Any]) -> list[tuple[int, str]]:
    lines = []
    for lineno, line in enumerate(report["text"].splitlines(), start=1):
        stripped = line.strip()
        if len(stripped) >= 12:
            lines.append((lineno, stripped))
    return lines


class DataAdapter(Adapter):
    """Analyzes imported real snapshots (no network, no writes outside workspace)."""

    name = "data"
    kind = "data"
    is_mock = False

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}

    def _candidate_keywords(self, task: dict[str, Any], context: dict[str, Any]) -> list[str]:
        cand = context.get("candidate") or {}
        return list(cand.get("keywords") or task.get("constraints", {}).get("keywords") or [])

    def execute(self, task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
        role = task["role"]
        run_id = task["run_id"]
        candidate_id = task["candidate_id"]
        keywords = self._candidate_keywords(task, context)
        records = context.get("records") or []
        reports = context.get("reports") or []
        round_no = int(context.get("round", 1))

        if role in (C.ROLE_COLLECTOR, C.ROLE_ANALYST):
            return self._problem_analysis(task, context, keywords, records, round_no)
        if role == C.ROLE_MARKET:
            return self._report_analysis(task, keywords, reports, role=C.ROLE_MARKET)
        if role == C.ROLE_TECHNICAL:
            return self._report_analysis(task, keywords, reports, role=C.ROLE_TECHNICAL)
        if role == C.ROLE_REVIEWER:
            return self._independent_review(task, context)
        return TaskResult(task_id=task["task_id"], status=C.RESULT_FAILED, error=f"unsupported role {role}", usage={})

    # ----- problem discovery over raw normalized records -----
    def _problem_analysis(
        self, task: dict[str, Any], context: dict[str, Any], keywords: list[str], records: list[dict[str, Any]],
        round_no: int,
    ) -> TaskResult:
        run_id = task["run_id"]
        candidate_id = task["candidate_id"]
        matched: list[tuple[dict[str, Any], list[str]]] = []
        for rec in records:
            corpus = f"{rec.get('title', '')} {rec.get('text', '')}"
            hits = _kw_match(corpus, keywords)
            if hits:
                matched.append((rec, hits))

        # De-duplicate by record dedup key (already unique) and keep everything.
        evidence_records: list[dict[str, Any]] = []
        findings: list[dict[str, Any]] = []
        contradictions: list[str] = []
        gaps: list[str] = []
        problem_keys: set[str] = set()
        xhs_count = 0
        bili_count = 0
        question_like = 0
        for rec, hits in matched:
            excerpt_source = f"{rec.get('title', '')} {rec.get('text', '')}".strip()
            excerpt = sanitize_external_text(excerpt_source, max_len=900)
            grade, rationale = classify_signal_grade(excerpt_source)
            content_hash = sha256_text(normalize_text(excerpt_source))
            note_hash = stable_hash([rec["dedup_key"], content_hash], 14)
            evidence_id = f"ev_{note_hash}"
            limitations = list(rec.get("limitations") or [])
            if rec["source_type"] == "xiaohongshu_note":
                limitations.append("search_card_title_only_no_body")
            if rec["source_type"] == "xiaohongshu_comment":
                limitations.append("comment_author_unavailable")
            if rec["source_type"] == "bilibili_video":
                limitations.append("title_and_metadata_only")
            if rec.get("prompt_injection_markers"):
                limitations.append("external_content_contains_instruction_like_text_treated_as_data")
            limitations.append("snapshot_from_previous_research_round_not_live")
            evidence_records.append({
                "evidence_id": evidence_id,
                "run_id": run_id,
                "candidate_id": candidate_id,
                "source_type": rec["source_type"],
                "source_url_or_local_ref": rec["source_url"],
                "captured_at": rec["captured_at"],
                "published_at": rec.get("published_at"),
                "content_hash": content_hash,
                "excerpt": excerpt,
                "claim_ids": ["problem", "keyword_match:" + hits[0]],
                "collection_method": rec.get("collection_method") or "unknown",
                "access_scope": rec.get("access_scope") or "unknown",
                "quality": "medium" if rec["source_type"] in ("xiaohongshu_note", "xiaohongshu_comment") else "low",
                "independence_group": rec.get("independence_group") or rec["platform"],
                "limitations": limitations,
                "signal_grade": grade,
                "grade_rationale": rationale,
                "dedup_key": rec["dedup_key"],
                "raw_ref": rec.get("raw_ref"),
                "mock": False,
            })
            problem_keys.add(rec["dedup_key"])
            if rec["platform"] == "xiaohongshu":
                xhs_count += 1
            elif rec["platform"] == "bilibili":
                bili_count += 1
            if QUESTION_RE.search(excerpt_source):
                question_like += 1

        findings.append({
            "kind": C.FINDING_FACT,
            "claim": f"matched {len(matched)} deduplicated records for {candidate_id} keywords {keywords} "
                     f"(xiaohongshu={xhs_count}, bilibili={bili_count}, question_like={question_like})",
            "confidence": "medium",
        })
        findings.append({
            "kind": C.FINDING_INFERENCE,
            "claim": f"keyword-matched records are demand signals only; they do not prove willingness to pay for {candidate_id}",
            "confidence": "medium",
        })
        if not matched:
            gaps.append("no_matching_real_records_for_configured_keywords")
        if len(problem_keys) < 5:
            gaps.append(f"distinct_problems={len(problem_keys)} below G1 threshold 5")
        if xhs_count == 0 or bili_count == 0:
            limitations_note = "only one platform contributed matched records"
            findings.append({
                "kind": C.FINDING_UNKNOWN,
                "claim": f"{limitations_note}; cross-platform coverage incomplete",
                "confidence": "low",
            })
        return TaskResult(
            task_id=task["task_id"],
            status=C.RESULT_SUCCESS if matched else C.RESULT_PARTIAL,
            findings=findings,
            evidence_ids=[e["evidence_id"] for e in evidence_records],
            contradictions=contradictions,
            gaps=gaps,
            proposed_next_tasks=[],
            usage={"tokens": 0, "cost_usd": 0.0, "wall_seconds": 0.01},
            error=None,
            evidence_records=evidence_records,
        )

    # ----- market / technical evidence from archived reports (secondary) -----
    def _report_analysis(self, task: dict[str, Any], keywords: list[str], reports: list[dict[str, Any]], role: str) -> TaskResult:
        run_id = task["run_id"]
        candidate_id = task["candidate_id"]
        evidence_records: list[dict[str, Any]] = []
        findings: list[dict[str, Any]] = []
        contradictions: list[str] = []
        gaps: list[str] = []
        base_claim = "market" if role == C.ROLE_MARKET else "technical"
        matched_lines = 0
        for report in reports:
            for lineno, line in _report_lines(report):
                hits = _kw_match(line, keywords)
                if not hits:
                    continue
                # Filter generic header lines with too little substance.
                if len(line) < 18:
                    continue
                matched_lines += 1
                excerpt = sanitize_external_text(line, max_len=600)
                content_hash = sha256_text(normalize_text(f"{report['id']}:{lineno}:{line}"))
                evidence_id = "ev_" + stable_hash([report["id"], lineno, content_hash], 14)
                claims = [base_claim]
                if NEGATIVE_RE.search(line):
                    claims.append("counter")
                if ECON_RE.search(line):
                    claims.append("economics")
                    claims.append("pricing")
                if claims == [base_claim] and base_claim == "market":
                    claims.append("counter")
                evidence_records.append({
                    "evidence_id": evidence_id,
                    "run_id": run_id,
                    "candidate_id": candidate_id,
                    "source_type": "report_archive",
                    "source_url_or_local_ref": f"{report['path']}#L{lineno}",
                    "captured_at": report["captured_at"],
                    "published_at": None,
                    "content_hash": content_hash,
                    "excerpt": excerpt,
                    "claim_ids": claims + ["keyword_match:" + hits[0], "secondary_unverified"],
                    "collection_method": "archived_prior_research_report_scan",
                    "access_scope": "read_only_archive",
                    "quality": "low",
                    "independence_group": f"report_archive:{report['id']}",
                    "limitations": [
                        "secondary_report_content_not_independently_verified",
                        "same_prior_investigation_may_share_sampling_bias",
                        "report_quotes_not_primary_evidence",
                    ],
                    "signal_grade": C.GRADE_NONE,
                    "grade_rationale": "archived report summary, not a primary paid-signal record",
                    "dedup_key": f"report:{report['id']}:L{lineno}:{base_claim}",
                    "raw_ref": f"raw/report-{report['id']}.md",
                    "mock": False,
                })
        if role == C.ROLE_MARKET:
            findings.append({
                "kind": C.FINDING_FACT,
                "claim": f"archived reports mention {matched_lines} lines relevant to {candidate_id}; "
                         f"secondary sources, not independently verified",
                "confidence": "low",
            })
            findings.append({
                "kind": C.FINDING_UNKNOWN,
                "claim": f"direct A/B paid evidence for {candidate_id} is not established by archived reports; prior review found 0 direct paid mappings",
                "confidence": "medium",
            })
            contradictions.append("prior report maps surface A/B signals to other products/services (0 direct)")
            gaps.append("no_direct_ab_paid_evidence_for_this_product")
            gaps.append("competitor_pricing_is_secondary_not_live_verified")
        else:
            findings.append({
                "kind": C.FINDING_FACT,
                "claim": f"archived reports mention {matched_lines} technical/data lines relevant to {candidate_id}; "
                         f"public docs summary only, no interface/production call verified",
                "confidence": "low",
            })
            findings.append({
                "kind": C.FINDING_INFERENCE,
                "claim": f"core data for {candidate_id} likely requires authorized export/API qualification; public scraping cannot reliably provide it",
                "confidence": "medium",
            })
            gaps.append("technical_boundaries_from_secondary_report_only")
            gaps.append("api_authorization_and_field_coverage_not_call_verified")
        if matched_lines == 0:
            gaps.append("no_report_lines_matched_candidate_keywords")
        return TaskResult(
            task_id=task["task_id"],
            status=C.RESULT_PARTIAL if evidence_records else C.RESULT_PARTIAL,
            findings=findings,
            evidence_ids=[e["evidence_id"] for e in evidence_records],
            contradictions=contradictions,
            gaps=gaps,
            proposed_next_tasks=[],
            usage={"tokens": 0, "cost_usd": 0.0, "wall_seconds": 0.02},
            error=None,
            evidence_records=evidence_records,
        )

    # ----- independent review as automated checklist (not a human/LLM reviewer) -----
    def _independent_review(self, task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
        run_id = task["run_id"]
        candidate_id = task["candidate_id"]
        counts = context.get("counts") or {}
        ab_signals = int(counts.get("ab_signals", 0))
        market = int(counts.get("market", 0))
        technical = int(counts.get("technical", 0))
        problems = int(counts.get("problems", 0))
        notes: list[str] = []
        gaps: list[str] = []
        contradictions: list[str] = []
        if ab_signals < 2:
            notes.append(f"only {ab_signals} A/B paid signals (<2 required by G2)")
            gaps.append("ab_signals_below_threshold")
        if problems < 5:
            notes.append(f"only {problems} distinct problems (<5 required by G1)")
            gaps.append("distinct_problems_below_threshold")
        if market == 0:
            notes.append("no market/pricing evidence archived")
            gaps.append("market_evidence_missing")
        if technical == 0:
            notes.append("no technical/data-availability evidence archived")
            gaps.append("technical_evidence_missing")
        notes.append("secondary report content is not independently verified; paid-demand claim not established")
        verdict = C.VERDICT_CONDITIONAL if (ab_signals < 2 or market == 0 or technical == 0) else C.VERDICT_PASS
        if verdict == C.VERDICT_CONDITIONAL:
            contradictions.append("no direct A/B paid evidence mapped to this candidate in archived reports")
        excerpt = f"[AUTOMATED REVIEW CHECKLIST] {candidate_id}: " + "; ".join(notes)
        content_hash = sha256_text(normalize_text(excerpt))
        evidence_id = "ev_" + stable_hash(["review", candidate_id, content_hash], 14)
        record = {
            "evidence_id": evidence_id,
            "run_id": run_id,
            "candidate_id": candidate_id,
            "source_type": "other",
            "source_url_or_local_ref": f"ode://run/{run_id}/review/{candidate_id}",
            "captured_at": "2026-12-23T00:00:00+00:00",
            "published_at": None,
            "content_hash": content_hash,
            "excerpt": excerpt[:900],
            "claim_ids": ["review", "counter"],
            "collection_method": "deterministic_review_checklist_not_independent_human_or_llm",
            "access_scope": "internal_audit",
            "quality": "low",
            "independence_group": f"review:{run_id}",
            "limitations": [
                "automated_checklist_not_independent_human_or_llm_reviewer",
                "no_new_external_evidence_collected",
            ],
            "signal_grade": C.GRADE_NONE,
            "grade_rationale": "review record, not a paid signal",
            "dedup_key": f"review:{run_id}:{candidate_id}",
            "raw_ref": None,
            "mock": False,
        }
        return TaskResult(
            task_id=task["task_id"],
            status=C.RESULT_SUCCESS,
            findings=[{
                "kind": C.FINDING_INFERENCE,
                "claim": excerpt[:400],
                "evidence_ids": [evidence_id],
                "confidence": "low",
            }],
            evidence_ids=[evidence_id],
            contradictions=contradictions,
            gaps=gaps,
            proposed_next_tasks=[],
            usage={"tokens": 0, "cost_usd": 0.0, "wall_seconds": 0.01},
            error=None,
            verdict=verdict,
            review_notes=notes,
            evidence_records=[record],
        )

