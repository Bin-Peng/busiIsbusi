"""Stage gates G1-G6 and decision aggregation (workflow sections 8-9)."""

from __future__ import annotations

from typing import Any

from . import constants as C
from . import scoring


HARD_GATES = {"G3_technical"}


def _ev_sort_key(ev: dict[str, Any]) -> tuple[str, str]:
    return (str(ev.get("dedup_key", "")), str(ev.get("evidence_id", "")))


def _classify(evidence: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {
        "problem": [],
        "paid": [],
        "market": [],
        "technical": [],
        "economics": [],
        "counter": [],
        "review": [],
    }
    for ev in sorted(evidence, key=_ev_sort_key):
        claims = set(ev.get("claim_ids") or [])
        source_type = ev.get("source_type", "")
        if "counter" in claims or "counterexample" in claims:
            groups["counter"].append(ev)
        if "review" in claims or source_type == "review":
            groups["review"].append(ev)
        if "economics" in claims or "pricing" in claims:
            groups["economics"].append(ev)
        if "technical" in claims or source_type in {"official_doc", "authorized_export"}:
            groups["technical"].append(ev)
        if "market" in claims or "competitor" in claims:
            groups["market"].append(ev)
        if "paid" in claims or ev.get("signal_grade") in C.AB_GRADES:
            groups["paid"].append(ev)
        if (
            "problem" in claims
            or "pain" in claims
            or source_type in {"xiaohongshu_note", "xiaohongshu_comment", "bilibili_video", "bilibili_comment"}
        ) and ev.get("signal_grade") not in C.AB_GRADES:
            groups["problem"].append(ev)
    return groups


def _covered_problem_keys(evidence: list[dict[str, Any]]) -> set[str]:
    keys = set()
    for ev in evidence:
        if ev.get("source_type") == "mock":
            # Mock evidence is separated from real data; it still forms
            # problems in mock runs, but carries mock=True for reporting.
            pass
        keys.add(ev.get("dedup_key") or ev.get("content_hash") or ev.get("evidence_id"))
    return keys


def _source_groups(evidence: list[dict[str, Any]]) -> set[str]:
    return {ev.get("independence_group") or ev.get("source_type") or "unknown" for ev in evidence}


def _evidence_version(evidence: list[dict[str, Any]]) -> str:
    parts = sorted(f"{ev.get('dedup_key', ev.get('evidence_id'))}:{ev.get('signal_grade', 'NONE')}" for ev in evidence)
    from .util import stable_hash
    return stable_hash(parts, 16)


def evaluate_gates(
    evidence: list[dict[str, Any]],
    *,
    thresholds: dict[str, Any] | None = None,
    review_verdict: str | None = None,
    review_notes: list[str] | None = None,
    approval: dict[str, Any] | None = None,
    economics: dict[str, Any] | None = None,
    hard_block: bool | None = None,
    hard_block_reason: str | None = None,
) -> dict[str, Any]:
    """Evaluate G1-G6 from evidence records and reviewer/approval state."""
    thresholds = {**C.DEFAULT_THRESHOLDS, **(thresholds or {})}
    groups = _classify(evidence)
    problem_ev = groups["problem"]
    problem_keys = _covered_problem_keys(problem_ev)
    problem_groups = _source_groups(problem_ev)
    ab_ev = [ev for ev in {e["evidence_id"]: e for e in groups["paid"]}.values() if ev.get("signal_grade") in C.AB_GRADES]
    ab_groups = _source_groups(ab_ev)

    g1_details = {
        "distinct_problems": len(problem_keys),
        "required_problems": thresholds["g1_min_distinct_problems"],
        "independent_source_groups": len(problem_groups),
        "required_source_groups": thresholds["g1_min_independent_source_groups"],
        "source_groups": sorted(problem_groups),
    }
    if len(problem_keys) >= thresholds["g1_min_distinct_problems"] and len(problem_groups) >= thresholds["g1_min_independent_source_groups"]:
        g1 = C.GATE_PASS
    elif len(problem_keys) == 0:
        g1 = C.GATE_UNKNOWN
    else:
        g1 = C.GATE_FAIL

    # G2 commercial: A/B signals + investigation coverage.
    g2_details = {
        "ab_signals": len(ab_ev),
        "required_ab_signals": thresholds["g2_min_ab_signals"],
        "independent_source_groups": len(ab_groups),
        "market_evidence": len(groups["market"]),
        "counterexamples": len(groups["counter"]),
        "pricing_evidence": len(groups["economics"]),
        "unsolved_gaps": [],
    }
    if not groups["market"]:
        g2_details["unsolved_gaps"].append("existing_paid_products_and_alternatives_not_investigated")
    if not groups["counter"]:
        g2_details["unsolved_gaps"].append("no_counterexample_or_dissatisfaction_sampling")
    if len(ab_ev) < thresholds["g2_min_ab_signals"]:
        g2_details["unsolved_gaps"].append(
            f"direct_ab_paid_signals_below_threshold ({len(ab_ev)}/{thresholds['g2_min_ab_signals']})"
        )
    if len(ab_ev) >= thresholds["g2_min_ab_signals"] and len(ab_groups) >= 1:
        g2 = C.GATE_PASS if not g2_details["unsolved_gaps"] else C.GATE_PASS_WITH_LIMITS
    elif len(ab_ev) > 0:
        g2 = C.GATE_CONDITIONAL
    else:
        g2 = C.GATE_FAIL

    # G3 technical: must have documented technical/data boundary and no hard block.
    g3_details = {
        "technical_evidence": len(groups["technical"]),
        "hard_block": bool(hard_block),
        "hard_block_reason": hard_block_reason or "",
        "required_boundaries": [
            "required_data_fields", "authorization_method", "acquisition_stability",
            "platform_rules", "accuracy_boundaries", "licensing",
        ],
    }
    if hard_block is True:
        g3 = C.GATE_FAIL
        g3_details["unsolved_gaps"] = ["critical_data_unavailable_without_compliant_alternative"]
    elif hard_block is False or groups["technical"]:
        g3 = C.GATE_PASS if groups["technical"] else C.GATE_CONDITIONAL
        g3_details["unsolved_gaps"] = [] if groups["technical"] else ["technical_evidence_missing"]
    else:
        g3 = C.GATE_UNKNOWN
        g3_details["unsolved_gaps"] = ["technical_and_data_availability_not_assessed"]

    # G4 economics: documented estimate; never claim profitability without data.
    g4_details = {
        "economics_evidence": len(groups["economics"]),
        "model": economics or {},
        "claim_scope": "estimated ranges only; profitability unverified unless actual transaction data exists",
    }
    if economics and economics.get("price") is not None and economics.get("variable_cost") is not None:
        g4 = C.GATE_PASS_WITH_LIMITS
        g4_details["unsolved_gaps"] = [] if economics.get("fixed_cost") is not None else ["fixed_cost_estimate_missing"]
    elif groups["economics"]:
        g4 = C.GATE_CONDITIONAL
        g4_details["unsolved_gaps"] = ["price_and_cost_estimate_has_gaps"]
    else:
        g4 = C.GATE_UNKNOWN
        g4_details["unsolved_gaps"] = ["no_pricing_or_cost_evidence"]

    # G5 review
    g5_details = {
        "review_verdict": review_verdict,
        "review_notes": list(review_notes or []),
        "evidence_samples": len(groups["counter"]) + len(groups["paid"]),
    }
    if review_verdict == C.VERDICT_PASS:
        g5 = C.GATE_PASS
    elif review_verdict == C.VERDICT_CONDITIONAL:
        g5 = C.GATE_CONDITIONAL
    elif review_verdict == C.VERDICT_VETO:
        g5 = C.GATE_FAIL
        g5_details["unsolved_gaps"] = ["independent_reviewer_veto"]
    else:
        g5 = C.GATE_PENDING
        g5_details["unsolved_gaps"] = ["independent_review_not_completed"]

    # G6 human approval
    g6_details = {
        "approval": approval or None,
        "scope_required": ["candidate_id", "evidence_version", "mvp_scope", "cost_ceiling", "acceptance_metrics"],
    }
    if approval and approval.get("valid"):
        g6 = C.GATE_PASS
    elif approval and approval.get("present") and not approval.get("valid"):
        g6 = C.GATE_FAIL
        g6_details["unsolved_gaps"] = ["approval_invalid_or_report_hash_mismatch"]
    else:
        g6 = C.GATE_PENDING
        g6_details["unsolved_gaps"] = ["human_approval_required"]

    gates = {
        "G1_demand": {"status": g1, "details": g1_details},
        "G2_commercial": {"status": g2, "details": g2_details},
        "G3_technical": {"status": g3, "details": g3_details},
        "G4_economics": {"status": g4, "details": g4_details},
        "G5_review": {"status": g5, "details": g5_details},
        "G6_human": {"status": g6, "details": g6_details},
    }
    hard_failures = [name for name in HARD_GATES if gates[name]["status"] == C.GATE_FAIL]
    return {
        "gates": gates,
        "hard_failures": hard_failures,
        "evidence_version": _evidence_version(evidence),
        "counts": {
            "evidence_total": len(evidence),
            "problems": len(problem_keys),
            "source_groups": len(problem_groups),
            "ab_signals": len(ab_ev),
            "market": len(groups["market"]),
            "technical": len(groups["technical"]),
            "economics": len(groups["economics"]),
            "counterexamples": len(groups["counter"]),
        },
    }


def aggregate_decision(
    *,
    gates_result: dict[str, Any],
    scorecard: dict[str, Any],
    thresholds: dict[str, Any] | None = None,
    review_verdict: str | None = None,
    review_rationale: str = "",
) -> dict[str, Any]:
    """Combine gates and score into a decision recommendation."""
    thresholds = {**C.DEFAULT_THRESHOLDS, **(thresholds or {})}
    gates = gates_result["gates"]
    hard_failures = list(gates_result.get("hard_failures", []))
    g1 = gates["G1_demand"]["status"]
    g2 = gates["G2_commercial"]["status"]
    g3 = gates["G3_technical"]["status"]
    g4 = gates["G4_economics"]["status"]
    g5 = gates["G5_review"]["status"]
    g6 = gates["G6_human"]["status"]

    reasons: list[str] = []
    next_action = "CONTINUE_VALIDATION"

    if hard_failures:
        recommendation = C.REJECTED
        next_action = "REJECT"
        reasons.append(f"hard gate failed: {', '.join(hard_failures)}")
    elif review_verdict == C.VERDICT_VETO:
        recommendation = C.REJECTED if g5 == C.GATE_FAIL and scorecard.get("score") is not None and scorecard["score"] < thresholds["go_score"] else C.VALIDATE
        next_action = "CHALLENGE_OR_REJECT"
        reasons.append("independent reviewer veto: major dispute must be resolved or candidate rejected")
    elif g1 == C.GATE_FAIL or g1 == C.GATE_UNKNOWN:
        recommendation = "INSUFFICIENT_EVIDENCE"
        next_action = "ADD_EVIDENCE"
        reasons.append(f"G1 demand not met ({gates['G1_demand']['details']})")
    elif g2 == C.GATE_FAIL:
        recommendation = "INSUFFICIENT_EVIDENCE"
        next_action = "ADD_EVIDENCE"
        reasons.append("G2 commercial: no A/B paid signal")
    elif g3 == C.GATE_FAIL:
        recommendation = C.REJECTED
        next_action = "REJECT"
        reasons.append("G3 technical hard block")
    elif g5 == C.GATE_CONDITIONAL:
        recommendation = "INSUFFICIENT_EVIDENCE"
        next_action = "REVIEW_OR_ADD_EVIDENCE"
        reasons.append("reviewer conditional: unresolved major dispute")
    elif g5 == C.GATE_PENDING:
        recommendation = "NEEDS_REVIEW"
        next_action = "DISPATCH_REVIEW"
        reasons.append("independent review pending")
    elif g4 in {C.GATE_UNKNOWN, C.GATE_CONDITIONAL}:
        recommendation = "INSUFFICIENT_EVIDENCE"
        next_action = "ADD_EVIDENCE"
        reasons.append("G4 economics incomplete")
    elif g2 == C.GATE_CONDITIONAL:
        recommendation = "INSUFFICIENT_EVIDENCE"
        next_action = "ADD_EVIDENCE"
        reasons.append("G2 commercial partially met")
    else:
        recommendation = scorecard.get("recommendation", "INSUFFICIENT_EVIDENCE")
        if recommendation == "GO" and gates["G6_human"]["status"] != C.GATE_PASS:
            next_action = "WAIT_APPROVAL"
            reasons.append("all gates pass; human approval required before MVP")
        elif recommendation == "GO" and gates["G6_human"]["status"] == C.GATE_PASS:
            next_action = "MVP_VALIDATION"
            reasons.append("all gates and human approval valid")
        elif recommendation == "NO_GO":
            next_action = "REJECT"
            reasons.append("score below NO-GO threshold")
        else:
            next_action = "ADD_EVIDENCE"
            reasons.append("score in validation band or coverage incomplete")

    # G6 can never be bypassed.
    if recommendation == "GO" and gates["G6_human"]["status"] != C.GATE_PASS:
        recommendation = "WAIT_APPROVAL"
        next_action = "WAIT_APPROVAL"

    return {
        "recommendation": recommendation,
        "next_action": next_action,
        "reasons": reasons,
        "gates": gates,
        "gate_failures": [
            name for name, gate in gates.items()
            if gate["status"] in {C.GATE_FAIL, C.GATE_UNKNOWN, C.GATE_CONDITIONAL, C.GATE_PENDING}
        ],
        "score": scorecard,
        "review_verdict": review_verdict,
        "review_rationale": review_rationale,
        "human_approval_required": gates["G6_human"]["status"] != C.GATE_PASS,
        "thresholds": thresholds,
    }


def gate_summary(gates_result: dict[str, Any]) -> list[dict[str, str]]:
    rows = []
    for name, gate in gates_result["gates"].items():
        rows.append({"gate": name, "status": gate["status"]})
    return rows

