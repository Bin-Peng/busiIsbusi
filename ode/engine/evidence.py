"""Evidence normalization, grading, deduplication and provenance checks."""

from __future__ import annotations

import re
from typing import Any

from . import constants as C
from . import schemas
from .util import (
    canonical_url,
    detect_prompt_injection,
    extract_xhs_note_id,
    normalize_text,
    sanitize_external_text,
    sha256_text,
    stable_hash,
    text_hash,
)


GRADE_DESCRIPTIONS = {
    C.GRADE_A: "可核实真实交易/付款",
    C.GRADE_B: "明确询价或寻求付费服务",
    C.GRADE_C: "明确时间/人工成本",
    C.GRADE_D: "抱怨或求助",
    C.GRADE_NONE: "无付费信号",
}

GRADE_RULES = [
    (C.GRADE_A, [
        re.compile(r"已付款|已支付|已下单|已购买|付了\s*[￥¥$]?\d|买过|续费|订单截图|发票|付款截图|支付成功|paid|succeeded payment|invoice", re.I),
    ]),
    (C.GRADE_B, [
        re.compile(r"求推荐.{0,12}(工具|软件|服务|代做|外包)|有没有.{0,12}(付费|收费|代做|外包|工具)|哪里可以买|多少钱|收费标准|报价单|价格表|想找人|求付费|询价|找人代做|付费求", re.I),
    ]),
    (C.GRADE_C, [
        re.compile(r"每天|每周|花了.{0,6}(小时|天)|人工|手动|自己算|花时间|一直在|反复|改了半天|对账|手动上传|截图", re.I),
    ]),
    (C.GRADE_D, [
        re.compile(r"怎么办|求助|不会|不懂|为什么|为啥|没流量|没人看|限流|被封|恶意退款|没佣金|不涨粉|太难|崩溃|求教|请问", re.I),
    ]),
]


def classify_signal_grade(text: str) -> tuple[str, str]:
    """Classify paid-signal grade A-D. This measures payment signal, not source trust."""
    cleaned = normalize_text(text)
    for grade, patterns in GRADE_RULES:
        for pattern in patterns:
            match = pattern.search(cleaned)
            if match:
                return grade, f"matched /{pattern.pattern}/ on '{match.group(0)[:40]}'"
    return C.GRADE_NONE, "no payment signal pattern matched"


def make_evidence_id(platform: str, source_key: str, content_hash: str) -> str:
    digest = stable_hash([platform, source_key, content_hash], 14)
    return f"ev_{digest}"


def dedup_key_for(
    *,
    source_type: str,
    source_url_or_local_ref: str,
    content_hash: str,
    platform_note_id: str | None = None,
    canonical: str | None = None,
) -> str:
    """Dedup priority: platform content id > canonical URL > content hash."""
    if platform_note_id:
        return f"pid:{platform_note_id}"
    canonical_url_value = canonical_url(canonical or source_url_or_local_ref)
    if canonical_url_value and canonical_url_value.startswith(("http://", "https://", "/")):
        return f"url:{stable_hash(canonical_url_value, 24)}"
    return f"hash:{text_hash(content_hash)}"


def normalize_evidence(
    raw: dict[str, Any],
    *,
    run_id: str,
    candidate_id: str | None = None,
) -> dict[str, Any]:
    """Build a schema-valid evidence record from a partial raw dict.

    Missing required provenance fields raise SchemaValidationError. External
    text is sanitized and prompt-injection markers are recorded as limitations
    rather than acted upon.
    """
    platform = str(raw.get("platform") or raw.get("source_type") or "other")
    excerpt_raw = raw.get("excerpt")
    if not excerpt_raw:
        raise schemas.SchemaValidationError(["$.excerpt: missing required evidence excerpt"])
    excerpt = sanitize_external_text(str(excerpt_raw), max_len=1200)
    content_hash = raw.get("content_hash") or sha256_text(normalize_text(excerpt))
    source_ref = raw.get("source_url_or_local_ref") or raw.get("url") or raw.get("ref")
    if not source_ref:
        raise schemas.SchemaValidationError(["$.source_url_or_local_ref: missing provenance reference"])

    platform_hint = "xiaohongshu" if (str(platform).startswith("xiaohongshu") or "xiaohongshu.com" in str(source_ref)) else None
    note_id = raw.get("platform_note_id") or extract_xhs_note_id(str(source_ref))
    canonical = raw.get("canonical_source") or canonical_url(str(source_ref), platform=platform_hint)
    stored_ref = canonical if (note_id and str(source_ref).startswith(("http://", "https://", "/"))) else str(source_ref).split("?", 1)[0]
    dedup_key = raw.get("dedup_key") or dedup_key_for(
        source_type=str(raw.get("source_type", "other")),
        source_url_or_local_ref=str(source_ref),
        content_hash=str(content_hash),
        platform_note_id=note_id,
        canonical=canonical,
    )

    grade = raw.get("signal_grade")
    grade_rationale = raw.get("grade_rationale", "")
    if grade not in C.SIGNAL_GRADES:
        grade, grade_rationale = classify_signal_grade(excerpt)

    limitations = list(raw.get("limitations") or [])
    injections = detect_prompt_injection(excerpt)
    if injections:
        limitations.append(
            "external_content_contains_instruction_like_text_treated_as_data:" + ",".join(injections)
        )
    if not raw.get("published_at"):
        limitations.append("published_at_missing_or_unparsed")
    if not raw.get("captured_at"):
        limitations.append("captured_at_inferred_from_import_time")
    if raw.get("mock"):
        limitations.append("MOCK_DATA_NOT_REAL_RESEARCH")

    evidence = {
        "evidence_id": raw.get("evidence_id") or make_evidence_id(
            str(platform), str(note_id or canonical or content_hash), str(content_hash)
        ),
        "run_id": run_id,
        "candidate_id": candidate_id or raw.get("candidate_id"),
        "source_type": raw.get("source_type", "other"),
        "source_url_or_local_ref": str(stored_ref),
        "captured_at": raw.get("captured_at") or raw.get("imported_at") or "1970-01-01T00:00:00+00:00",
        "published_at": raw.get("published_at"),
        "content_hash": str(content_hash),
        "excerpt": excerpt,
        "claim_ids": list(raw.get("claim_ids") or []),
        "collection_method": raw.get("collection_method") or "unknown",
        "access_scope": raw.get("access_scope") or "read_only",
        "quality": raw.get("quality") or "unknown",
        "independence_group": raw.get("independence_group") or raw.get("platform") or str(raw.get("source_type", "unknown")),
        "limitations": limitations,
        "signal_grade": grade,
        "grade_rationale": grade_rationale,
        "dedup_key": dedup_key,
        "mock": bool(raw.get("mock")),
    }
    # Validate against JSON schema before returning.
    schemas.validate_evidence(evidence)
    return evidence


def check_provenance(evidence: dict[str, Any]) -> list[str]:
    """Return provenance errors for an evidence record (empty if valid)."""
    errors = schemas.validate_with_schema("evidence", evidence)
    if not evidence.get("content_hash"):
        errors.append("missing content_hash")
    if not evidence.get("captured_at"):
        errors.append("missing captured_at")
    if not evidence.get("collection_method"):
        errors.append("missing collection_method")
    if not evidence.get("access_scope"):
        errors.append("missing access_scope")
    if not evidence.get("excerpt"):
        errors.append("missing excerpt")
    return errors


def separate_real_and_mock(evidence: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    real = [ev for ev in evidence if not ev.get("mock") and ev.get("source_type") != "mock"]
    mock = [ev for ev in evidence if ev.get("mock") or ev.get("source_type") == "mock"]
    return {"real": real, "mock": mock}


def evidence_coverage_stats(evidence: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(evidence)
    by_grade: dict[str, int] = {}
    by_source: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for ev in evidence:
        grade = ev.get("signal_grade", C.GRADE_NONE)
        by_grade[grade] = by_grade.get(grade, 0) + 1
        src = ev.get("independence_group", "unknown")
        by_source[src] = by_source.get(src, 0) + 1
        st = ev.get("source_type", "other")
        by_type[st] = by_type.get(st, 0) + 1
    return {
        "total": total,
        "real": sum(1 for ev in evidence if not ev.get("mock")),
        "mock": sum(1 for ev in evidence if ev.get("mock")),
        "by_grade": by_grade,
        "by_independence_group": by_source,
        "by_source_type": by_type,
    }

