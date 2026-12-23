"""Enums, thresholds and protocol constants for ODE."""

from __future__ import annotations

# Run stages (workflow section 3)
INIT = "INIT"
DISCOVER = "DISCOVER"
CLUSTER = "CLUSTER"
VALIDATE = "VALIDATE"
REVIEW = "REVIEW"
DECIDE = "DECIDE"
WAIT_APPROVAL = "WAIT_APPROVAL"
MVP_VALIDATION = "MVP_VALIDATION"
CLOSED = "CLOSED"
REJECTED = "REJECTED"
PAUSED = "PAUSED"
BLOCKED = "BLOCKED"

RUN_STAGES = [
    INIT,
    DISCOVER,
    CLUSTER,
    VALIDATE,
    REVIEW,
    DECIDE,
    WAIT_APPROVAL,
    MVP_VALIDATION,
    CLOSED,
    REJECTED,
    PAUSED,
    BLOCKED,
]

ACTIVE_RUN_STAGES = [DISCOVER, CLUSTER, VALIDATE, REVIEW, DECIDE, WAIT_APPROVAL, MVP_VALIDATION]
TERMINAL_RUN_STAGES = {CLOSED, REJECTED}
RECOVERABLE_RUN_STAGES = {PAUSED, BLOCKED}

# Candidate statuses
DISCOVERED = "DISCOVERED"
VALIDATING = "VALIDATING"
REVIEW_PENDING = "REVIEW_PENDING"
DECIDED = "DECIDED"
APPROVED = "APPROVED"
CANDIDATE_STATUSES = [
    DISCOVERED,
    VALIDATING,
    REVIEW_PENDING,
    DECIDED,
    WAIT_APPROVAL,
    APPROVED,
    MVP_VALIDATION,
    CLOSED,
    REJECTED,
    PAUSED,
    BLOCKED,
]

# Task statuses (workflow section 5)
TASK_PENDING = "PENDING"
TASK_RUNNING = "RUNNING"
TASK_SUCCEEDED = "SUCCEEDED"
TASK_FAILED = "FAILED"
TASK_BLOCKED = "BLOCKED"
TASK_CANCELLED = "CANCELLED"
TASK_STATUSES = [
    TASK_PENDING,
    TASK_RUNNING,
    TASK_SUCCEEDED,
    TASK_FAILED,
    TASK_BLOCKED,
    TASK_CANCELLED,
]
TERMINAL_TASK_STATUSES = {TASK_SUCCEEDED, TASK_FAILED, TASK_BLOCKED, TASK_CANCELLED}

# Result statuses (workflow section 5)
RESULT_SUCCESS = "SUCCESS"
RESULT_PARTIAL = "PARTIAL"
RESULT_BLOCKED = "BLOCKED"
RESULT_FAILED = "FAILED"
RESULT_STATUSES = [RESULT_SUCCESS, RESULT_PARTIAL, RESULT_BLOCKED, RESULT_FAILED]

# Logical roles (workflow section 2)
ROLE_COLLECTOR = "collector"
ROLE_ANALYST = "analyst"
ROLE_MARKET = "market_researcher"
ROLE_TECHNICAL = "technical_researcher"
ROLE_REVIEWER = "independent_reviewer"
ROLES = [
    ROLE_COLLECTOR,
    ROLE_ANALYST,
    ROLE_MARKET,
    ROLE_TECHNICAL,
    ROLE_REVIEWER,
]

# Finding kinds (workflow section 5)
FINDING_FACT = "FACT"
FINDING_INFERENCE = "INFERENCE"
FINDING_UNKNOWN = "UNKNOWN"
FINDING_KINDS = [FINDING_FACT, FINDING_INFERENCE, FINDING_UNKNOWN]

# Paid-signal grades (workflow section 7)
GRADE_A = "A"
GRADE_B = "B"
GRADE_C = "C"
GRADE_D = "D"
GRADE_NONE = "NONE"
SIGNAL_GRADES = [GRADE_A, GRADE_B, GRADE_C, GRADE_D, GRADE_NONE]
AB_GRADES = {GRADE_A, GRADE_B}

# Review verdicts (result extension)
VERDICT_PASS = "PASS"
VERDICT_CONDITIONAL = "CONDITIONAL"
VERDICT_VETO = "VETO"
REVIEW_VERDICTS = [VERDICT_PASS, VERDICT_CONDITIONAL, VERDICT_VETO]

# Gate statuses
GATE_PASS = "PASS"
GATE_PASS_WITH_LIMITS = "PASS_WITH_LIMITS"
GATE_CONDITIONAL = "CONDITIONAL"
GATE_FAIL = "FAIL"
GATE_UNKNOWN = "UNKNOWN"
GATE_PENDING = "PENDING"

# Scoring dimensions and default weights (workflow section 9)
DIMENSION_WEIGHTS = {
    "demand_strength": 20,
    "paid_evidence": 25,
    "technical_feasibility": 20,
    "competitive_differentiation": 15,
    "retention": 10,
    "unit_economics": 10,
}

DIMENSION_LABELS = {
    "demand_strength": "需求强度",
    "paid_evidence": "付费证据",
    "technical_feasibility": "技术可行性",
    "competitive_differentiation": "竞争差异化",
    "retention": "持续使用",
    "unit_economics": "单位经济性",
}

DEFAULT_THRESHOLDS = {
    # Gate G1 (workflow section 8)
    "g1_min_distinct_problems": 5,
    "g1_min_independent_source_groups": 2,
    # Gate G2
    "g2_min_ab_signals": 2,
    # Gate G5
    "review_min_evidence_samples": 2,
    # Decision thresholds (workflow section 9)
    "go_score": 75,
    "validate_score": 55,
    # Loop bounds (workflow section 4)
    "max_followup_rounds_per_candidate": 3,
    "max_retries_per_task": 2,
    "max_concurrency": 3,
    "task_timeout_seconds": 1200,
    "run_timeout_seconds": 7200,
    "no_progress_limit": 2,
    "max_tasks_per_run": 80,
}

DEFAULT_BUDGET = {
    "max_tasks": 80,
    "max_tool_calls": 500,
    "max_tokens": 500000,
    "max_cost_usd": 5.0,
    "reserve_for_review": 2,
}

DEFAULT_SOURCE_POLICY = {
    "read_only": True,
    "allow_external_writes": False,
    "allow_purchase": False,
    "allow_login_state_changes": False,
    "allow_private_messages": False,
    "allow_posting": False,
    "allowed_sources": [
        "imported_raw_data",
        "report_archive",
        "public_web",
        "authorized_read_only_export",
        "existing_evidence",
    ],
    "forbidden_sources": [
        "private_backend",
        "purchased_seller_contact",
        "credential_store",
        "unverified_oauth_token",
    ],
}

