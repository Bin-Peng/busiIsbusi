"""Evidence-weighted scoring for ODE candidates (workflow section 9)."""

from __future__ import annotations

from typing import Any

from . import constants as C


DIMENSIONS = list(C.DIMENSION_WEIGHTS.keys())


def _as_dimension_entry(value: Any) -> dict[str, Any]:
    if value is None:
        return {"score": None, "rationale": "unknown (no evidence)"}
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return {"score": float(value), "rationale": ""}
    if isinstance(value, dict):
        score = value.get("score")
        if score is not None:
            score = float(score)
            if not 0.0 <= score <= 5.0:
                raise ValueError(f"dimension score must be within 0..5, got {score}")
        return {"score": score, "rationale": str(value.get("rationale", ""))}
    raise TypeError(f"unsupported dimension value: {value!r}")


def compute_scorecard(
    dimensions: dict[str, Any],
    *,
    weights: dict[str, float] | None = None,
    thresholds: dict[str, float] | None = None,
    gates_passed: bool = True,
    gate_failures: list[str] | None = None,
) -> dict[str, Any]:
    """Compute weighted 0-100 score with explicit coverage and possible range.

    Unknown dimensions are never filled with zero. ``score`` is None when no
    dimension is known. ``min_possible_score`` treats unknown dimensions as 0
    and ``max_possible_score`` treats unknown dimensions as 5; the range width
    therefore reflects evidence coverage rather than a point estimate.
    """
    weights = dict(weights or C.DIMENSION_WEIGHTS)
    thresholds = dict(thresholds or C.DEFAULT_THRESHOLDS)
    total_weight = sum(weights.values())
    if total_weight <= 0:
        raise ValueError("total weight must be positive")

    entries: dict[str, dict[str, Any]] = {}
    known_weight = 0.0
    raw_points = 0.0
    unknown_weight = 0.0
    for dim in weights:
        entry = _as_dimension_entry(dimensions.get(dim))
        entry["weight"] = weights[dim]
        entry["label"] = C.DIMENSION_LABELS.get(dim, dim)
        entries[dim] = entry
        if entry["score"] is None:
            unknown_weight += weights[dim]
        else:
            known_weight += weights[dim]
            raw_points += entry["score"] / 5.0 * weights[dim]

    coverage = round(known_weight / total_weight, 4)
    normalized = round(raw_points / total_weight * 100.0, 2)
    min_possible = round(raw_points / total_weight * 100.0, 2)
    max_possible = round((raw_points + unknown_weight) / total_weight * 100.0, 2)
    known_only_score = round(raw_points / known_weight * 100.0, 2) if known_weight > 0 else None

    go_score = float(thresholds.get("go_score", 75))
    validate_score = float(thresholds.get("validate_score", 55))

    if coverage == 0:
        recommendation = "INSUFFICIENT_EVIDENCE"
    elif coverage < 1.0:
        # Unknown dimensions cannot be treated as zero; only a fully evidenced
        # candidate can be recommended GO.
        if max_possible < validate_score:
            recommendation = "NO_GO"
        elif max_possible < go_score:
            recommendation = "VALIDATE"
        else:
            recommendation = "VALIDATE"
    elif normalized >= go_score:
        recommendation = "GO"
    elif normalized >= validate_score:
        recommendation = "VALIDATE"
    else:
        recommendation = "NO_GO"

    if recommendation == "GO" and not gates_passed:
        recommendation = "NO_GO"
    if recommendation == "GO" and coverage < 1.0:
        recommendation = "VALIDATE"

    return {
        "dimensions": entries,
        "weights": weights,
        "known_weight": known_weight,
        "total_weight": total_weight,
        "coverage": coverage,
        "score": normalized if coverage > 0 else None,
        "known_only_score": known_only_score,
        "min_possible_score": min_possible,
        "max_possible_score": max_possible,
        "thresholds": {"go_score": go_score, "validate_score": validate_score},
        "gates_passed": gates_passed,
        "gate_failures": gate_failures or [],
        "recommendation": recommendation,
        "formula": "sum(score_i/5 * weight_i) / total_weight * 100; unknown dimensions excluded from point score and reported as range",
    }


def compute_economics(
    *,
    price: float | None = None,
    variable_cost: float | None = None,
    fixed_cost: float | None = None,
    assumptions: list[str] | None = None,
) -> dict[str, Any]:
    """Unit contribution and breakeven customers (workflow section 8, G4).

    Missing inputs stay None and are reported as unknown; no profitability claim
    is made when data is absent.
    """
    unit_contribution = None
    breakeven = None
    if price is not None and variable_cost is not None:
        unit_contribution = round(price - variable_cost, 4)
        if fixed_cost is not None:
            if unit_contribution > 0:
                breakeven = round(fixed_cost / unit_contribution, 2)
            else:
                breakeven = None
    return {
        "price": price,
        "variable_cost": variable_cost,
        "fixed_cost": fixed_cost,
        "unit_contribution": unit_contribution,
        "breakeven_customers": breakeven,
        "breakeven_defined": bool(breakeven is not None),
        "assumptions": assumptions or [],
        "claim_scope": "model estimate only; not verified profitability",
    }


def heuristic_dimensions(
    *,
    problem_count: int,
    source_groups: int,
    ab_signals: int,
    market_evidence: int,
    technical_evidence: int,
    economics_evidence: int,
    counterexamples: int = 0,
    economics_model: bool = False,
) -> dict[str, dict[str, Any]]:
    """Derive a defensible starting scorecard from evidence counts.

    These are evidence-coverage heuristics for the offline trial, not market
    truth. Every dimension states its rationale so a reviewer can challenge it.
    """
    dims: dict[str, dict[str, Any]] = {}
    if problem_count <= 0:
        dims["demand_strength"] = {"score": None, "rationale": "no deduplicated user problems"}
    else:
        demand_score = min(5.0, 1.0 + problem_count * 0.4 + max(0, source_groups - 1) * 0.5)
        dims["demand_strength"] = {
            "score": round(demand_score, 2),
            "rationale": f"{problem_count} distinct problems across {source_groups} independent source groups",
        }

    if ab_signals > 0:
        dims["paid_evidence"] = {
            "score": min(5.0, 2.0 + ab_signals * 1.0),
            "rationale": f"{ab_signals} independent A/B paid signals",
        }
    elif market_evidence > 0:
        dims["paid_evidence"] = {
            "score": 1.0,
            "rationale": "market/pricing evidence exists but no direct A/B paid signal",
        }
    else:
        dims["paid_evidence"] = {"score": None, "rationale": "no paid or pricing evidence"}

    if technical_evidence <= 0:
        dims["technical_feasibility"] = {"score": None, "rationale": "no technical/data-availability evidence"}
    else:
        dims["technical_feasibility"] = {
            "score": min(5.0, 2.0 + technical_evidence * 0.8),
            "rationale": f"{technical_evidence} technical/data-availability evidence records",
        }

    if market_evidence > 0:
        dims["competitive_differentiation"] = {
            "score": max(0.5, 3.5 - min(1.0, counterexamples * 0.15)),
            "rationale": f"{market_evidence} competitor/alternative records, {counterexamples} counterexamples",
        }
        dims["retention"] = {
            "score": 2.0,
            "rationale": "retention/repeat-use assumption derived from market evidence; not verified by cohort data",
        }
    else:
        dims["competitive_differentiation"] = {"score": None, "rationale": "no competitor evidence"}
        dims["retention"] = {"score": None, "rationale": "no retention evidence"}

    if economics_evidence > 0:
        dims["unit_economics"] = {
            "score": 3.5 if economics_model else 2.5,
            "rationale": f"{economics_evidence} pricing/cost evidence records; "
                         + ("model estimate present but profitability unverified" if economics_model else "profitability unverified"),
        }
    else:
        dims["unit_economics"] = {"score": None, "rationale": "no documented unit economics"}
    return dims

