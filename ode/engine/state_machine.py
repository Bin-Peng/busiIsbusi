"""Explicit state transitions for runs and candidates."""

from __future__ import annotations

from . import constants as C


class TransitionError(ValueError):
    """Raised when a state transition is not allowed by the workflow."""


RUN_TRANSITIONS: dict[str, set[str]] = {
    C.INIT: {C.DISCOVER, C.PAUSED, C.BLOCKED},
    C.DISCOVER: {C.CLUSTER, C.VALIDATE, C.PAUSED, C.BLOCKED},
    C.CLUSTER: {C.VALIDATE, C.PAUSED, C.BLOCKED},
    C.VALIDATE: {C.VALIDATE, C.REVIEW, C.DECIDE, C.PAUSED, C.BLOCKED},
    C.REVIEW: {C.VALIDATE, C.DECIDE, C.PAUSED, C.BLOCKED},
    C.DECIDE: {C.WAIT_APPROVAL, C.REJECTED, C.VALIDATE, C.PAUSED, C.BLOCKED},
    C.WAIT_APPROVAL: {C.MVP_VALIDATION, C.DECIDE, C.PAUSED, C.BLOCKED},
    C.MVP_VALIDATION: {C.CLOSED, C.PAUSED, C.BLOCKED},
    C.CLOSED: set(),
    C.REJECTED: set(),
    C.PAUSED: set(C.ACTIVE_RUN_STAGES),
    C.BLOCKED: set(C.ACTIVE_RUN_STAGES),
}


CANDIDATE_TRANSITIONS: dict[str, set[str]] = {
    C.DISCOVERED: {C.VALIDATING, C.PAUSED, C.BLOCKED},
    C.VALIDATING: {C.DISCOVERED, C.REVIEW_PENDING, C.DECIDED, C.REJECTED, C.PAUSED, C.BLOCKED},
    C.REVIEW_PENDING: {C.VALIDATING, C.DECIDED, C.REJECTED, C.PAUSED, C.BLOCKED},
    C.DECIDED: {C.WAIT_APPROVAL, C.REJECTED, C.VALIDATING, C.PAUSED, C.BLOCKED},
    C.WAIT_APPROVAL: {C.APPROVED, C.DECIDED, C.REJECTED, C.PAUSED, C.BLOCKED},
    C.APPROVED: {C.MVP_VALIDATION, C.WAIT_APPROVAL, C.PAUSED, C.BLOCKED},
    C.MVP_VALIDATION: {C.CLOSED, C.PAUSED, C.BLOCKED},
    C.CLOSED: set(),
    C.REJECTED: set(),
    C.PAUSED: set(C.CANDIDATE_STATUSES) - {C.CLOSED, C.REJECTED, C.PAUSED},
    C.BLOCKED: set(C.CANDIDATE_STATUSES) - {C.CLOSED, C.REJECTED, C.BLOCKED},
}


def can_transition_run(current: str, target: str) -> bool:
    if current not in RUN_TRANSITIONS:
        return False
    if target not in C.RUN_STAGES:
        return False
    return target in RUN_TRANSITIONS[current]


def assert_run_transition(current: str, target: str) -> None:
    if not can_transition_run(current, target):
        raise TransitionError(f"illegal run transition: {current} -> {target}")


def can_transition_candidate(current: str, target: str) -> bool:
    if current not in CANDIDATE_TRANSITIONS:
        return False
    if target not in C.CANDIDATE_STATUSES:
        return False
    return target in CANDIDATE_TRANSITIONS[current]


def assert_candidate_transition(current: str, target: str) -> None:
    if not can_transition_candidate(current, target):
        raise TransitionError(f"illegal candidate transition: {current} -> {target}")


class ApprovalRequired(TransitionError):
    """Raised when a transition requires a valid human approval."""


def assert_enters_mvp(status: str, valid_approval: bool) -> None:
    """Commercial MVP validation is gated on a current human approval."""
    if status != C.WAIT_APPROVAL:
        raise TransitionError(f"candidate must be WAIT_APPROVAL before MVP, got {status}")
    if not valid_approval:
        raise ApprovalRequired("commercial MVP requires a current human approval for this candidate/report hash")


def path_to_run(current: str, target: str) -> list[str]:
    """Shortest legal run-stage path, preferring forward progress over side states.

    PAUSED/BLOCKED can technically resume to any active stage, but stage
    progression paths must not use them as shortcuts. If the current stage is
    itself PAUSED/BLOCKED, resume to DISCOVER first.
    """
    if current == target:
        return [target]
    if current in {C.PAUSED, C.BLOCKED}:
        if target == C.DISCOVER:
            return [C.DISCOVER]
        return [C.DISCOVER] + path_to_run(C.DISCOVER, target)
    if target == C.REJECTED and current != C.DECIDE:
        # DECIDE is the only legitimate gateway to REJECTED; never route through
        # BLOCKED as a shortcut.
        return path_to_run(current, C.DECIDE) + [C.REJECTED]
    forward_order = [C.INIT, C.DISCOVER, C.CLUSTER, C.VALIDATE, C.REVIEW, C.DECIDE, C.WAIT_APPROVAL, C.MVP_VALIDATION, C.CLOSED]
    if target in forward_order and current in forward_order:
        start, end = forward_order.index(current), forward_order.index(target)
        if start < end:
            path: list[str] = []
            cursor = current
            for nxt in forward_order[start + 1:end + 1]:
                if can_transition_run(cursor, nxt):
                    path.append(nxt)
                    cursor = nxt
                elif nxt == C.CLOSED and can_transition_run(cursor, C.REJECTED):
                    # CLOSED is only reachable via MVP_VALIDATION; caller shouldn't
                    # request CLOSED from a non-MVP stage.
                    break
                else:
                    # Skip stages not directly reachable (e.g. VALIDATE->REVIEW is valid,
                    # DECIDE->WAIT_APPROVAL is valid). Fall back to BFS.
                    path = []
                    break
            if path and path[-1] == target:
                return path
    queue: list[list[str]] = [[current]]
    seen = {current}
    while queue:
        path = queue.pop(0)
        for nxt in RUN_TRANSITIONS.get(path[-1], set()):
            if nxt == target:
                return path[1:] + [nxt]
            if nxt not in seen:
                seen.add(nxt)
                queue.append(path + [nxt])
    raise TransitionError(f"no legal run path: {current} -> {target}")


def path_to_candidate(current: str, target: str) -> list[str]:
    if current == target:
        return [target]
    queue: list[list[str]] = [[current]]
    seen = {current}
    while queue:
        path = queue.pop(0)
        for nxt in CANDIDATE_TRANSITIONS.get(path[-1], set()):
            if nxt == target:
                return path[1:] + [nxt]
            if nxt not in seen:
                seen.add(nxt)
                queue.append(path + [nxt])
    raise TransitionError(f"no legal candidate path: {current} -> {target}")

