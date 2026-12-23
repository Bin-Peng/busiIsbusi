"""SQLite persistence layer with a single-writer transactional model."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from typing import Any, Iterator

from . import constants as C
from . import state_machine as SM
from .util import stable_hash, utcnow, iso


SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS schema_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    domain TEXT NOT NULL,
    config_json TEXT NOT NULL,
    stage TEXT NOT NULL,
    status TEXT NOT NULL,
    budget_json TEXT NOT NULL,
    budget_used_json TEXT NOT NULL,
    report_hash TEXT,
    approval_version INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS candidates (
    candidate_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    title TEXT NOT NULL,
    problem_summary TEXT NOT NULL,
    status TEXT NOT NULL,
    cluster_key TEXT NOT NULL,
    keywords_json TEXT NOT NULL,
    score_json TEXT,
    decision_json TEXT,
    notes_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    candidate_id TEXT NOT NULL REFERENCES candidates(candidate_id),
    role TEXT NOT NULL,
    objective TEXT NOT NULL,
    questions_json TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL,
    allowed_sources_json TEXT NOT NULL,
    constraints_json TEXT NOT NULL,
    expected_output_schema TEXT NOT NULL,
    parent_task_id TEXT,
    attempt INTEGER NOT NULL DEFAULT 1,
    deadline TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL,
    lease_owner TEXT,
    lease_expires_at TEXT,
    proposed_by_task_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS results (
    result_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL UNIQUE REFERENCES tasks(task_id),
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    schema_valid INTEGER NOT NULL,
    ingested_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence (
    evidence_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    candidate_id TEXT,
    source_type TEXT NOT NULL,
    source_url_or_local_ref TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    published_at TEXT,
    content_hash TEXT NOT NULL,
    excerpt TEXT NOT NULL,
    claim_ids_json TEXT NOT NULL,
    collection_method TEXT NOT NULL,
    access_scope TEXT NOT NULL,
    quality TEXT NOT NULL,
    independence_group TEXT NOT NULL,
    limitations_json TEXT NOT NULL,
    signal_grade TEXT NOT NULL,
    grade_rationale TEXT NOT NULL DEFAULT '',
    dedup_key TEXT NOT NULL UNIQUE,
    raw_ref TEXT,
    mock INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS candidate_evidence (
    candidate_id TEXT NOT NULL REFERENCES candidates(candidate_id),
    evidence_id TEXT NOT NULL REFERENCES evidence(evidence_id),
    linked_at TEXT NOT NULL,
    PRIMARY KEY (candidate_id, evidence_id)
);

CREATE TABLE IF NOT EXISTS decisions (
    decision_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    candidate_id TEXT,
    stage_from TEXT NOT NULL,
    stage_to TEXT NOT NULL,
    action TEXT NOT NULL,
    reason TEXT NOT NULL,
    gap TEXT NOT NULL DEFAULT '',
    expected_evidence TEXT NOT NULL DEFAULT '',
    stop_condition TEXT NOT NULL DEFAULT '',
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    score_json TEXT,
    report_hash TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS approvals (
    approval_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    candidate_id TEXT NOT NULL REFERENCES candidates(candidate_id),
    report_hash TEXT NOT NULL,
    approver_note TEXT NOT NULL DEFAULT '',
    scope_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    expires_at TEXT,
    revoked_at TEXT
);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    kind TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


class WriterLock:
    """Process-local writer lock; combined with BEGIN IMMEDIATE for cross-process safety."""

    def __init__(self) -> None:
        self._lock = threading.RLock()

    def __enter__(self) -> "WriterLock":
        self._lock.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._lock.release()


class Database:
    def __init__(self, path: str):
        self.path = path
        self._writer_lock = WriterLock()
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._conn = sqlite3.connect(path, isolation_level=None, timeout=30.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._writer_lock:
            self._conn.executescript(SCHEMA_SQL)
            self._conn.execute("BEGIN IMMEDIATE")
            self._conn.execute(
                "INSERT OR IGNORE INTO schema_meta(key, value) VALUES('schema_version', '1')"
            )
            self._conn.execute("COMMIT")

    def close(self) -> None:
        self._conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._writer_lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield self._conn
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
            else:
                self._conn.execute("COMMIT")

    # ----- runs -----
    def create_run(self, run_id: str, domain: str, config: dict[str, Any], budget: dict[str, Any], stage: str = C.INIT) -> None:
        now = iso()
        with self.transaction() as conn:
            conn.execute(
                """INSERT INTO runs(run_id, domain, config_json, stage, status, budget_json, budget_used_json,
                   report_hash, approval_version, created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (run_id, domain, json.dumps(config, ensure_ascii=False), stage, "ACTIVE",
                 json.dumps(budget, ensure_ascii=False), json.dumps({}, ensure_ascii=False),
                 None, 0, now, now),
            )

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["config"] = json.loads(data.pop("config_json"))
        data["budget"] = json.loads(data.pop("budget_json"))
        data["budget_used"] = json.loads(data.pop("budget_used_json"))
        return data

    def list_runs(self) -> list[dict[str, Any]]:
        rows = self._conn.execute("SELECT * FROM runs ORDER BY created_at DESC").fetchall()
        out = []
        for row in rows:
            data = dict(row)
            data["config"] = json.loads(data.pop("config_json"))
            data["budget"] = json.loads(data.pop("budget_json"))
            data["budget_used"] = json.loads(data.pop("budget_used_json"))
            out.append(data)
        return out

    def update_run(self, run_id: str, **fields: Any) -> None:
        allowed = {"stage", "status", "budget_used_json", "report_hash", "approval_version", "config_json"}
        sets = []
        values = []
        for key, value in fields.items():
            if key not in allowed:
                raise KeyError(key)
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            sets.append(f"{key}=?")
            values.append(value)
        sets.append("updated_at=?")
        values.append(iso())
        values.append(run_id)
        with self.transaction() as conn:
            conn.execute(f"UPDATE runs SET {', '.join(sets)} WHERE run_id=?", values)

    def transition_run(self, run_id: str, target: str, *, gap: str = "", expected_evidence: str = "", stop_condition: str = "") -> None:
        run = self.get_run(run_id)
        if not run:
            raise KeyError(run_id)
        SM.assert_run_transition(run["stage"], target)
        if target in {C.PAUSED, C.BLOCKED}:
            pass
        with self.transaction() as conn:
            conn.execute(
                "UPDATE runs SET stage=?, updated_at=? WHERE run_id=?",
                (target, iso(), run_id),
            )
            self._insert_decision(
                conn, run_id, None, run["stage"], target, "ROLLBACK" if target in (C.DISCOVER, C.CLUSTER, C.VALIDATE) else "DISPATCH",
                f"run stage -> {target}", gap, expected_evidence, stop_condition,
            )

    # ----- candidates -----
    def create_candidate(self, candidate: dict[str, Any]) -> None:
        now = iso()
        with self.transaction() as conn:
            conn.execute(
                """INSERT INTO candidates(candidate_id, run_id, title, problem_summary, status, cluster_key,
                   keywords_json, score_json, decision_json, notes_json, created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    candidate["candidate_id"], candidate["run_id"], candidate["title"],
                    candidate["problem_summary"], candidate.get("status", C.DISCOVERED),
                    candidate["cluster_key"], json.dumps(candidate.get("keywords", []), ensure_ascii=False),
                    json.dumps(candidate.get("score"), ensure_ascii=False) if candidate.get("score") is not None else None,
                    json.dumps(candidate.get("decision"), ensure_ascii=False) if candidate.get("decision") is not None else None,
                    json.dumps(candidate.get("notes", []), ensure_ascii=False),
                    candidate.get("created_at", now), candidate.get("updated_at", now),
                ),
            )

    def get_candidate(self, candidate_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM candidates WHERE candidate_id=?", (candidate_id,)).fetchone()
        return self._candidate_from_row(row) if row else None

    def list_candidates(self, run_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM candidates WHERE run_id=? ORDER BY candidate_id", (run_id,)
        ).fetchall()
        return [self._candidate_from_row(r) for r in rows]

    def _candidate_from_row(self, row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["keywords"] = json.loads(data.pop("keywords_json"))
        data["notes"] = json.loads(data.pop("notes_json"))
        score = data.pop("score_json")
        data["score"] = json.loads(score) if score else None
        decision = data.pop("decision_json")
        data["decision"] = json.loads(decision) if decision else None
        return data

    def update_candidate(self, candidate_id: str, **fields: Any) -> None:
        allowed = {"status", "problem_summary", "score_json", "decision_json", "notes_json"}
        sets = []
        values = []
        for key, value in fields.items():
            if key not in allowed:
                raise KeyError(key)
            if key in {"score_json", "decision_json", "notes_json"} and not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False)
            sets.append(f"{key}=?")
            values.append(value)
        sets.append("updated_at=?")
        values.append(iso())
        values.append(candidate_id)
        with self.transaction() as conn:
            conn.execute(f"UPDATE candidates SET {', '.join(sets)} WHERE candidate_id=?", values)

    def transition_candidate(self, candidate_id: str, target: str, *, reason: str = "", gap: str = "", expected_evidence: str = "", stop_condition: str = "", action: str = "DISPATCH") -> None:
        cand = self.get_candidate(candidate_id)
        if not cand:
            raise KeyError(candidate_id)
        SM.assert_candidate_transition(cand["status"], target)
        if target in {C.VALIDATING, C.CLUSTER if hasattr(C, "CLUSTER") else C.VALIDATING, C.REVIEW_PENDING} and (gap or expected_evidence or stop_condition):
            if not (gap and expected_evidence and stop_condition):
                raise SM.TransitionError(
                    f"rollback {cand['status']} -> {target} requires gap, expected_evidence and stop_condition"
                )
        with self.transaction() as conn:
            conn.execute(
                "UPDATE candidates SET status=?, updated_at=? WHERE candidate_id=?",
                (target, iso(), candidate_id),
            )
            self._insert_decision(
                conn, cand["run_id"], candidate_id, cand["status"], target, action,
                reason or f"candidate -> {target}", gap, expected_evidence, stop_condition,
            )

    # ----- tasks -----
    def create_task(self, task: dict[str, Any], *, proposed_by_task_id: str | None = None) -> bool:
        """Insert a task by idempotency key. Returns False when already present."""
        now = iso()
        with self.transaction() as conn:
            existing = conn.execute(
                "SELECT task_id FROM tasks WHERE idempotency_key=?", (task["idempotency_key"],)
            ).fetchone()
            if existing:
                return False
            conn.execute(
                """INSERT INTO tasks(task_id, run_id, candidate_id, role, objective, questions_json,
                   evidence_refs_json, allowed_sources_json, constraints_json, expected_output_schema,
                   parent_task_id, attempt, deadline, idempotency_key, status, proposed_by_task_id,
                   created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    task["task_id"], task["run_id"], task["candidate_id"], task["role"], task["objective"],
                    json.dumps(task["questions"], ensure_ascii=False),
                    json.dumps(task["evidence_refs"], ensure_ascii=False),
                    json.dumps(task["allowed_sources"], ensure_ascii=False),
                    json.dumps(task["constraints"], ensure_ascii=False),
                    task["expected_output_schema"], task.get("parent_task_id"), task["attempt"],
                    task["deadline"], task["idempotency_key"], task.get("status", C.TASK_PENDING),
                    proposed_by_task_id, now, now,
                ),
            )
            return True

    def _task_from_row(self, row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["questions"] = json.loads(data.pop("questions_json"))
        data["evidence_refs"] = json.loads(data.pop("evidence_refs_json"))
        data["allowed_sources"] = json.loads(data.pop("allowed_sources_json"))
        data["constraints"] = json.loads(data.pop("constraints_json"))
        return data

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return self._task_from_row(row) if row else None

    def get_task_by_idempotency(self, key: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM tasks WHERE idempotency_key=?", (key,)).fetchone()
        return self._task_from_row(row) if row else None

    def list_tasks(self, run_id: str, *, status: str | None = None, candidate_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM tasks WHERE run_id=?"
        params: list[Any] = [run_id]
        if status:
            query += " AND status=?"
            params.append(status)
        if candidate_id:
            query += " AND candidate_id=?"
            params.append(candidate_id)
        query += " ORDER BY created_at, rowid"
        return [self._task_from_row(r) for r in self._conn.execute(query, params).fetchall()]

    def update_task(self, task_id: str, **fields: Any) -> None:
        allowed = {"status", "lease_owner", "lease_expires_at", "attempt", "deadline", "updated_at"}
        sets = []
        values = []
        for key, value in fields.items():
            if key not in allowed:
                raise KeyError(key)
            sets.append(f"{key}=?")
            values.append(value)
        sets.append("updated_at=?")
        values.append(iso())
        values.append(task_id)
        with self.transaction() as conn:
            conn.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE task_id=?", values)

    def claim_task(self, task_id: str, owner: str, lease_seconds: int = 300) -> bool:
        now = utcnow()
        expires = now.timestamp() + lease_seconds
        from datetime import datetime, timezone
        exp_iso = datetime.fromtimestamp(expires, tz=timezone.utc).isoformat(timespec="seconds")
        with self.transaction() as conn:
            cur = conn.execute(
                """UPDATE tasks SET status=?, lease_owner=?, lease_expires_at=?, updated_at=?
                   WHERE task_id=? AND status=?""",
                (C.TASK_RUNNING, owner, exp_iso, iso(), task_id, C.TASK_PENDING),
            )
            return cur.rowcount == 1

    def release_or_expire_leases(self, run_id: str, now: str | None = None) -> list[str]:
        """Mark expired RUNNING tasks FAILED (timeout) so the orchestrator can retry."""
        now = now or iso()
        expired: list[str] = []
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT task_id FROM tasks WHERE run_id=? AND status=? AND lease_expires_at IS NOT NULL AND lease_expires_at < ?",
                (run_id, C.TASK_RUNNING, now),
            ).fetchall()
            for row in rows:
                conn.execute(
                    "UPDATE tasks SET status=?, lease_owner=NULL, lease_expires_at=NULL, updated_at=? WHERE task_id=?",
                    (C.TASK_FAILED, now, row["task_id"]),
                )
                expired.append(row["task_id"])
        return expired

    # ----- results -----
    def save_result(self, task_id: str, run_id: str, status: str, payload: dict[str, Any], schema_valid: bool) -> str:
        result_id = f"res_{stable_hash([task_id, status], 16)}"
        now = iso()
        with self.transaction() as conn:
            existing = conn.execute("SELECT result_id FROM results WHERE task_id=?", (task_id,)).fetchone()
            if existing:
                return existing["result_id"]
            conn.execute(
                """INSERT INTO results(result_id, task_id, run_id, status, payload_json, schema_valid, ingested_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (result_id, task_id, run_id, status, json.dumps(payload, ensure_ascii=False),
                 1 if schema_valid else 0, now),
            )
            return result_id

    def get_result(self, task_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM results WHERE task_id=?", (task_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["payload"] = json.loads(data.pop("payload_json"))
        return data

    def list_results(self, run_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute("SELECT * FROM results WHERE run_id=? ORDER BY ingested_at, rowid", (run_id,)).fetchall()
        out = []
        for row in rows:
            data = dict(row)
            data["payload"] = json.loads(data.pop("payload_json"))
            out.append(data)
        return out

    # ----- evidence -----
    def add_evidence(self, evidence: dict[str, Any], raw_ref: str | None = None) -> tuple[str, bool]:
        """Insert evidence by dedup_key. Returns (evidence_id, inserted)."""
        now = iso()
        with self.transaction() as conn:
            existing = conn.execute(
                "SELECT evidence_id FROM evidence WHERE dedup_key=?", (evidence["dedup_key"],)
            ).fetchone()
            if existing:
                return existing["evidence_id"], False
            evidence_id = evidence["evidence_id"]
            # Ensure evidence_id uniqueness too.
            clash = conn.execute("SELECT dedup_key FROM evidence WHERE evidence_id=?", (evidence_id,)).fetchone()
            if clash:
                if clash["dedup_key"] != evidence["dedup_key"]:
                    # Keep both records: disambiguate the new evidence id.
                    evidence_id = f"{evidence_id}_{stable_hash(evidence['dedup_key'], 6)}"
                else:
                    return evidence_id, False
            conn.execute(
                """INSERT INTO evidence(evidence_id, run_id, candidate_id, source_type, source_url_or_local_ref,
                   captured_at, published_at, content_hash, excerpt, claim_ids_json, collection_method,
                   access_scope, quality, independence_group, limitations_json, signal_grade,
                   grade_rationale, dedup_key, raw_ref, mock, created_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    evidence_id, evidence["run_id"], evidence.get("candidate_id"),
                    evidence["source_type"], evidence["source_url_or_local_ref"],
                    evidence["captured_at"], evidence.get("published_at"), evidence["content_hash"],
                    evidence["excerpt"], json.dumps(evidence.get("claim_ids", []), ensure_ascii=False),
                    evidence["collection_method"], evidence["access_scope"], evidence["quality"],
                    evidence["independence_group"], json.dumps(evidence.get("limitations", []), ensure_ascii=False),
                    evidence.get("signal_grade", C.GRADE_NONE), evidence.get("grade_rationale", ""),
                    evidence["dedup_key"], raw_ref, 1 if evidence.get("mock") else 0, now,
                ),
            )
            return evidence_id, True

    def _evidence_from_row(self, row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["claim_ids"] = json.loads(data.pop("claim_ids_json"))
        data["limitations"] = json.loads(data.pop("limitations_json"))
        data["mock"] = bool(data.get("mock"))
        return data

    def get_evidence(self, evidence_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM evidence WHERE evidence_id=?", (evidence_id,)).fetchone()
        return self._evidence_from_row(row) if row else None

    def list_evidence(self, run_id: str, *, candidate_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM evidence WHERE run_id=?"
        params: list[Any] = [run_id]
        if candidate_id:
            query += " AND candidate_id=?"
            params.append(candidate_id)
        query += " ORDER BY created_at, rowid"
        return [self._evidence_from_row(r) for r in self._conn.execute(query, params).fetchall()]

    def count_evidence(self, run_id: str, candidate_id: str | None = None) -> int:
        if candidate_id:
            row = self._conn.execute(
                "SELECT COUNT(*) AS c FROM evidence WHERE run_id=? AND candidate_id=?", (run_id, candidate_id)
            ).fetchone()
        else:
            row = self._conn.execute("SELECT COUNT(*) AS c FROM evidence WHERE run_id=?", (run_id,)).fetchone()
        return int(row["c"])

    def link_evidence(self, candidate_id: str, evidence_id: str) -> bool:
        with self.transaction() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO candidate_evidence(candidate_id, evidence_id, linked_at) VALUES(?,?,?)",
                (candidate_id, evidence_id, iso()),
            )
            return cur.rowcount == 1

    def list_candidate_evidence(self, candidate_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            """SELECT e.* FROM evidence e JOIN candidate_evidence ce ON ce.evidence_id=e.evidence_id
               WHERE ce.candidate_id=? ORDER BY e.created_at, e.rowid""",
            (candidate_id,),
        ).fetchall()
        return [self._evidence_from_row(r) for r in rows]

    # ----- decisions -----
    def _insert_decision(
        self, conn: sqlite3.Connection, run_id: str, candidate_id: str | None, stage_from: str, stage_to: str,
        action: str, reason: str, gap: str = "", expected_evidence: str = "", stop_condition: str = "",
        evidence_ids: list[str] | None = None, score: dict[str, Any] | None = None,
        report_hash: str | None = None,
    ) -> str:
        now = iso()
        decision_id = f"dec_{stable_hash([run_id, candidate_id, stage_from, stage_to, action, len(reason), now], 12)}_{uuid.uuid4().hex[:6]}"
        conn.execute(
            """INSERT INTO decisions(decision_id, run_id, candidate_id, stage_from, stage_to, action, reason,
               gap, expected_evidence, stop_condition, evidence_ids_json, score_json, report_hash, created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                decision_id, run_id, candidate_id, stage_from, stage_to, action, reason, gap,
                expected_evidence, stop_condition,
                json.dumps(evidence_ids or [], ensure_ascii=False),
                json.dumps(score, ensure_ascii=False) if score is not None else None,
                report_hash, now,
            ),
        )
        return decision_id

    def add_decision(self, run_id: str, candidate_id: str | None, stage_from: str, stage_to: str, action: str,
                     reason: str, **extra: Any) -> str:
        with self.transaction() as conn:
            return self._insert_decision(conn, run_id, candidate_id, stage_from, stage_to, action, reason, **extra)

    def list_decisions(self, run_id: str, *, candidate_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM decisions WHERE run_id=?"
        params: list[Any] = [run_id]
        if candidate_id:
            query += " AND candidate_id=?"
            params.append(candidate_id)
        query += " ORDER BY created_at, rowid"
        rows = self._conn.execute(query, params).fetchall()
        out = []
        for row in rows:
            data = dict(row)
            data["evidence_ids"] = json.loads(data.pop("evidence_ids_json"))
            score = data.pop("score_json")
            data["score"] = json.loads(score) if score else None
            out.append(data)
        return out

    # ----- approvals -----
    def add_approval(self, run_id: str, candidate_id: str, report_hash: str, *, approver_note: str = "",
                     scope: dict[str, Any] | None = None) -> dict[str, Any]:
        approval_id = f"apr_{stable_hash([run_id, candidate_id, report_hash, iso()], 16)}"
        now = iso()
        with self.transaction() as conn:
            conn.execute(
                """INSERT INTO approvals(approval_id, run_id, candidate_id, report_hash, approver_note, scope_json, created_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (approval_id, run_id, candidate_id, report_hash, approver_note,
                 json.dumps(scope or {}, ensure_ascii=False), now),
            )
        return self.get_approval(approval_id)  # type: ignore[return-value]

    def get_approval(self, approval_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["scope"] = json.loads(data.pop("scope_json"))
        return data

    def find_valid_approval(self, run_id: str, candidate_id: str, report_hash: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            """SELECT * FROM approvals WHERE run_id=? AND candidate_id=? AND report_hash=?
               AND revoked_at IS NULL ORDER BY created_at DESC LIMIT 1""",
            (run_id, candidate_id, report_hash),
        ).fetchone()
        if not row:
            return None
        data = dict(row)
        data["scope"] = json.loads(data.pop("scope_json"))
        return data

    def list_approvals(self, run_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM approvals WHERE run_id=? ORDER BY created_at, rowid", (run_id,)
        ).fetchall()
        out = []
        for row in rows:
            data = dict(row)
            data["scope"] = json.loads(data.pop("scope_json"))
            out.append(data)
        return out

    # ----- events -----
    def add_event(self, run_id: str, kind: str, payload: dict[str, Any]) -> str:
        event_id = f"ev_{stable_hash([run_id, kind, payload, iso()], 12)}_{uuid.uuid4().hex[:6]}"
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO events(event_id, run_id, kind, payload_json, created_at) VALUES(?,?,?,?,?)",
                (event_id, run_id, kind, json.dumps(payload, ensure_ascii=False), iso()),
            )
        return event_id

    def list_events(self, run_id: str, *, kind: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM events WHERE run_id=?"
        params: list[Any] = [run_id]
        if kind:
            query += " AND kind=?"
            params.append(kind)
        query += " ORDER BY created_at, rowid"
        out = []
        for row in self._conn.execute(query, params).fetchall():
            data = dict(row)
            data["payload"] = json.loads(data.pop("payload_json"))
            out.append(data)
        return out

    # ----- snapshots -----
    def snapshot(self, run_id: str) -> dict[str, Any]:
        run = self.get_run(run_id)
        if not run:
            raise KeyError(run_id)
        return {
            "run": run,
            "candidates": self.list_candidates(run_id),
            "tasks": self.list_tasks(run_id),
            "results": self.list_results(run_id),
            "evidence": self.list_evidence(run_id),
            "decisions": self.list_decisions(run_id),
            "approvals": self.list_approvals(run_id),
            "events": self.list_events(run_id),
        }

