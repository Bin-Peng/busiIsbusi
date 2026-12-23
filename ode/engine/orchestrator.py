"""Main ODE orchestrator: durable state, schema validation, dynamic feedback loop.

The orchestrator is the single logical writer. Each loop iteration:
  1. reconciles expired leases and pending tasks,
  2. executes eligible tasks through the selected adapter,
  3. validates result + evidence schemas/provenance, ingests idempotently,
  4. evaluates evidence gaps, gates and scoring,
  5. decides next actions (dispatch / clarify / challenge / retry / reject / wait),
  6. persists decisions and newly created tasks before dispatch,
  7. repeats until no eligible tasks remain, budget is exhausted, or run ends.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

from ..adapters.base import Adapter, TaskResult
from ..adapters.data import DataAdapter
from ..adapters.harness import HarnessAdapter
from ..adapters.mock import MockAdapter
from ..adapters.orca import OrcaAdapter
from . import config as cfg
from . import constants as C
from . import gates as G
from . import importer
from . import schemas
from . import scoring
from . import state_machine as SM
from .db import Database
from .evidence import check_provenance, separate_real_and_mock
from .logging_util import RunLogger
from .util import iso, parse_iso, redact_text, sanitize_external_text, stable_hash, utcnow


class OrchestratorError(RuntimeError):
    pass


def make_adapter(name: str, config: dict[str, Any], records: list[dict[str, Any]] | None = None,
                 reports: list[dict[str, Any]] | None = None) -> Adapter:
    adapters_cfg = config.get("adapters", {})
    if name == "mock":
        script = adapters_cfg.get("mock", {}).get("script") or config.get("mock_script") or []
        return MockAdapter({"script": script})
    if name == "orca":
        return OrcaAdapter(adapters_cfg.get("orca", {}))
    if name == "harness":
        return HarnessAdapter(adapters_cfg.get("harness", {}))
    if name == "data":
        adapter = DataAdapter(adapters_cfg.get("data", {}))
        adapter_records = records or []
        adapter_reports = reports or []
        original_execute = adapter.execute

        def _execute(task: dict[str, Any], context: dict[str, Any]) -> TaskResult:
            ctx = dict(context)
            ctx.setdefault("records", adapter_records)
            ctx.setdefault("reports", adapter_reports)
            return original_execute(task, ctx)

        adapter.execute = _execute  # type: ignore[method-assign]
        return adapter
    raise OrchestratorError(f"unknown adapter: {name}")


class Orchestrator:
    def __init__(self, run_path: str, *, ledger: Any = None):
        self.run_path = os.path.abspath(run_path)
        self.db = Database(os.path.join(self.run_path, "state.sqlite"))
        self.logger = RunLogger(os.path.join(self.run_path, "logs", "run.log"))
        self.ledger = ledger
        self._suppress_events = False

    def close(self) -> None:
        self.db.close()

    # ------------------------- init -------------------------
    @classmethod
    def init_run(
        cls,
        *,
        run_id: str,
        domain: str,
        workspace: str | None = None,
        overrides: dict[str, Any] | None = None,
        import_data: bool = True,
        budget: dict[str, Any] | None = None,
        config_path: str | None = None,
    ) -> "Orchestrator":
        if config_path:
            with open(config_path, "r", encoding="utf-8") as handle:
                file_overrides = json.load(handle)
            overrides = {**(overrides or {}), **file_overrides}
        config = cfg.resolve_config(domain, overrides=overrides)
        ws = cfg.workspace_root(workspace)
        run_path = cfg.run_dir(ws, run_id)
        cfg.ensure_run_dirs(run_path)
        orch = cls(run_path)

        if orch.db.get_run(run_id):
            return orch

        merged_budget = {**C.DEFAULT_BUDGET, **config.get("budget", {}), **(budget or {})}
        orch.db.create_run(run_id, domain, config, merged_budget, stage=C.INIT)
        cfg.copy_config_snapshot(config, run_path)
        orch.logger.info("init_run", detail=f"run {run_id} created for domain {domain}", run_id=run_id)

        sources_cfg = cfg.load_sources()
        manifest: dict[str, Any] = {
            "run_id": run_id,
            "domain": domain,
            "created_at": iso(),
            "ode_version": "1.0.0",
            "config": {
                "domain": domain,
                "thresholds": config.get("thresholds"),
                "budget": merged_budget,
                "adapter_default": config.get("adapters", {}).get("default", "mock"),
            },
            "mock": False,
            "real_data": {},
            "blocked_adapters": {},
            "missing_data": [],
        }
        if import_data:
            archived = importer.archive_sources(run_path, sources_cfg)
            report_archives = importer.archive_reports(run_path, sources_cfg)
            normalized = importer.normalize_archived(run_path, archived, sources_cfg)
            manifest["real_data"] = {
                "sources": archived.get("sources", []),
                "reports": report_archives.get("reports", []),
                "r3_artifacts": report_archives.get("r3_artifacts", []),
                "normalization": normalized,
                "independently_verified": False,
            }
            manifest["missing_data"] = normalized.get("missing_sources", [])
            for src in archived.get("sources", []):
                orch.logger.log(
                    "import_source", source_id=src["id"], status=src["status"],
                    sha256=src.get("sha256"), size_bytes=src.get("size_bytes"),
                    detail=f"archived {src['id']} status={src['status']}",
                )
            for rep in report_archives.get("reports", []):
                orch.logger.log(
                    "import_report", source_id=rep["id"], status=rep["status"],
                    sha256=rep.get("sha256"), detail=f"report {rep['id']} status={rep['status']}",
                )

        # Probe real adapters (read-only) and record the facts.
        adapters_cfg = config.get("adapters", {})
        for adapter_name in ("orca", "harness"):
            if adapter_name in adapters_cfg:
                probe = make_adapter(adapter_name, config).probe()
                manifest["blocked_adapters"][adapter_name] = probe
                orch.logger.log("adapter_probe", adapter=adapter_name, probe=probe,
                                detail=f"probe {adapter_name}: available={probe.get('available')}")

        with open(os.path.join(run_path, "manifest.json"), "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)

        orch.db.transition_run(run_id, C.DISCOVER, gap="initial discovery", expected_evidence="candidate problem evidence", stop_condition="all candidates have initial evidence or are blocked")
        orch.logger.info("stage", detail="INIT -> DISCOVER", run_id=run_id)
        return orch

    # ------------------------- load -------------------------
    def load(self, run_id: str) -> dict[str, Any]:
        run = self.db.get_run(run_id)
        if not run:
            raise OrchestratorError(f"run not found: {run_id}")
        return run

    def manifest(self) -> dict[str, Any]:
        path = os.path.join(self.run_path, "manifest.json")
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def records(self) -> list[dict[str, Any]]:
        from .importer import load_normalized_records
        return load_normalized_records(self.run_path)

    def reports(self) -> list[dict[str, Any]]:
        sources_cfg = cfg.load_sources()
        out = []
        for report in sources_cfg.get("report_archives", []):
            path = os.path.abspath(os.path.expanduser(report["path"]))
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as handle:
                    out.append({
                        "id": report["id"], "path": path, "text": handle.read(),
                        "captured_at": report.get("captured_at") or "1970-01-01T00:00:00+00:00",
                    })
        return out

    # ------------------------- task creation -------------------------
    def _make_task(
        self,
        run_id: str,
        candidate_id: str,
        role: str,
        objective: str,
        questions: list[str],
        *,
        evidence_refs: list[str] | None = None,
        allowed_sources: list[str] | None = None,
        parent_task_id: str | None = None,
        attempt: int = 1,
        round_no: int = 1,
        proposed_by_task_id: str | None = None,
        constraints: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], bool]:
        run = self.load(run_id)
        thresholds = run["config"].get("thresholds", {})
        timeout_seconds = int(thresholds.get("task_timeout_seconds", C.DEFAULT_THRESHOLDS["task_timeout_seconds"]))
        deadline = iso(utcnow() + _timedelta(seconds=timeout_seconds))
        idempotency_key = stable_hash([run_id, candidate_id, role, round_no, attempt, objective], 24)
        task_id = f"task_{stable_hash([run_id, candidate_id, role, round_no, attempt], 12)}"
        task = {
            "task_id": task_id,
            "run_id": run_id,
            "candidate_id": candidate_id,
            "role": role,
            "objective": objective,
            "questions": questions,
            "evidence_refs": evidence_refs or [],
            "allowed_sources": allowed_sources or list(run["config"].get("source_policy", {}).get("allowed_sources", ["imported_raw_data"])),
            "constraints": {
                "read_only": True,
                "max_attempts": int(thresholds.get("max_retries_per_task", 2)) + 1,
                "timeout_seconds": timeout_seconds,
                "forbid_external_writes": True,
                **(constraints or {}),
            },
            "expected_output_schema": "result.schema.json",
            "parent_task_id": parent_task_id,
            "attempt": attempt,
            "deadline": deadline,
            "idempotency_key": idempotency_key,
            "status": C.TASK_PENDING,
        }
        # Hard caps: never create tasks beyond the per-run task or budget ceiling.
        budget_cap = int(run["budget"].get("max_tasks", 80))
        run_cap = int(thresholds.get("max_tasks_per_run", 80))
        cap = min(budget_cap, run_cap)
        if len(self.db.list_tasks(run_id)) >= cap:
            return task, False
        # Task protocol schema covers dispatch fields; runtime status/lease live in SQLite.
        schemas.validate_task({k: v for k, v in task.items() if k != "status"})
        inserted = self.db.create_task(task, proposed_by_task_id=proposed_by_task_id)
        if inserted:
            self.logger.log("task_created", task_id=task_id, candidate_id=candidate_id, role=role,
                            attempt=attempt, round=round_no, parent_task_id=parent_task_id, detail=objective)
        return task, inserted

    def create_candidates(self, run_id: str) -> list[dict[str, Any]]:
        run = self.load(run_id)
        existing = self.db.list_candidates(run_id)
        if existing:
            return existing
        domain_defs = run["config"].get("keywords", [])
        created = []
        for item in domain_defs:
            candidate = {
                "candidate_id": item["candidate_id"],
                "run_id": run_id,
                "title": item["title"],
                "problem_summary": item["problem_summary"],
                "status": C.DISCOVERED,
                "cluster_key": item["id"],
                "keywords": item["keywords"],
                "created_at": iso(),
                "updated_at": iso(),
                "notes": [f"query_templates: {item.get('query_templates', [])}"],
            }
            schemas.validate_candidate(candidate)
            self.db.create_candidate(candidate)
            created.append(candidate)
        self.logger.info("candidates_created", detail=f"created {len(created)} candidates from domain config", run_id=run_id)
        return created

    # ------------------------- budget -------------------------
    def _budget_used(self, run: dict[str, Any]) -> dict[str, Any]:
        used = dict(run.get("budget_used") or {})
        tasks = self.db.list_tasks(run_id=run["run_id"])
        used["tasks"] = len(tasks)
        used["tool_calls"] = sum(int((r.get("payload") or {}).get("usage", {}).get("tool_calls", 0)) for r in self.db.list_results(run["run_id"])) + len(tasks)
        used["tokens"] = sum(int((r.get("payload") or {}).get("usage", {}).get("tokens", 0)) for r in self.db.list_results(run["run_id"]))
        used["cost_usd"] = round(sum(float((r.get("payload") or {}).get("usage", {}).get("cost_usd", 0.0)) for r in self.db.list_results(run["run_id"])), 6)
        return used

    def _budget_remaining(self, run: dict[str, Any]) -> dict[str, Any]:
        used = self._budget_used(run)
        budget = run["budget"]
        return {
            "tasks": int(budget.get("max_tasks", 50)) - used.get("tasks", 0),
            "tool_calls": int(budget.get("max_tool_calls", 500)) - used.get("tool_calls", 0),
            "tokens": int(budget.get("max_tokens", 500000)) - used.get("tokens", 0),
            "cost_usd": round(float(budget.get("max_cost_usd", 5.0)) - used.get("cost_usd", 0.0), 6),
        }

    def _can_spend(self, run: dict[str, Any], tasks_needed: int = 1) -> bool:
        remaining = self._budget_remaining(run)
        reserve = int(run["budget"].get("reserve_for_review", 0))
        if remaining["tasks"] - reserve < tasks_needed:
            return False
        if remaining["tool_calls"] <= 0 or remaining["tokens"] <= 0 or remaining["cost_usd"] <= 0:
            return False
        return True

    # ------------------------- adapters -------------------------
    def _adapter(self, run: dict[str, Any], adapter_name: str | None) -> Adapter:
        name = adapter_name or run["config"].get("adapters", {}).get("default", "mock")
        return make_adapter(name, run["config"], records=self.records(), reports=self.reports())

    def _role_call_count(self, run_id: str, role: str, candidate_id: str) -> int:
        return sum(1 for t in self.db.list_tasks(run_id, candidate_id=candidate_id) if t["role"] == role)

    # ------------------------- result ingestion -------------------------
    def _validate_evidence_records(self, task: dict[str, Any], payload: dict[str, Any], run: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
        valid_records: list[dict[str, Any]] = []
        rejected: list[str] = []
        for index, rec in enumerate(payload.get("evidence_records") or []):
            if not isinstance(rec, dict):
                rejected.append(f"evidence_records[{index}]: not an object")
                continue
            candidate_rec = dict(rec)
            candidate_rec.setdefault("run_id", task["run_id"])
            candidate_rec.setdefault("candidate_id", task["candidate_id"])
            candidate_rec.setdefault("evidence_id", f"ev_{stable_hash([task['task_id'], index, candidate_rec.get('dedup_key')], 14)}")
            candidate_rec.setdefault("dedup_key", f"evrec:{stable_hash([candidate_rec.get('source_url_or_local_ref'), candidate_rec.get('content_hash')], 24)}")
            errors = check_provenance(candidate_rec)
            if errors:
                rejected.append(f"evidence_records[{index}]: " + "; ".join(errors))
                continue
            # Server-side sanitization: never store raw instruction-like content as executable.
            candidate_rec["excerpt"] = sanitize_external_text(str(candidate_rec.get("excerpt", "")), max_len=1200)
            valid_records.append(candidate_rec)
        return valid_records, rejected

    def _ingest_result(self, run: dict[str, Any], task: dict[str, Any], result: TaskResult) -> dict[str, Any]:
        run_id = run["run_id"]
        payload = result.to_payload()
        errors = schemas.validate_with_schema("result", payload)
        if errors:
            self.logger.log("result_invalid", task_id=task["task_id"], errors=errors[:20],
                            detail=f"schema invalid: {errors[:3]}")
            self.db.add_event(run_id, "result_invalid", {"task_id": task["task_id"], "errors": errors[:20]})
            self.db.update_task(task["task_id"], status=C.TASK_FAILED, lease_owner=None, lease_expires_at=None)
            return {"status": "INVALID", "errors": errors, "new_evidence": 0}

        # Existing result is idempotent (recovery / duplicate delivery).
        existing_result = self.db.get_result(task["task_id"])
        valid_records, rejected = self._validate_evidence_records(task, payload, run)
        if existing_result:
            self.logger.log("result_duplicate", task_id=task["task_id"],
                            detail=f"duplicate result ignored for task {task['task_id']}")
            self.db.add_event(run_id, "result_duplicate", {"task_id": task["task_id"], "result_id": existing_result["result_id"]})
            return {"status": "DUPLICATE", "new_evidence": 0, "result_id": existing_result["result_id"]}

        self.db.save_result(task["task_id"], run_id, result.status, payload, schema_valid=True)

        # Ingest evidence idempotently by dedup_key.
        inserted_ids: list[str] = []
        duplicate_ids: list[str] = []
        for rec in valid_records:
            ev_id, inserted = self.db.add_evidence(rec, raw_ref=None)
            if inserted:
                inserted_ids.append(ev_id)
                self.db.link_evidence(task["candidate_id"], ev_id)
            else:
                duplicate_ids.append(ev_id)
                self.db.link_evidence(task["candidate_id"], ev_id)

        task_status = {
            C.RESULT_SUCCESS: C.TASK_SUCCEEDED,
            C.RESULT_PARTIAL: C.TASK_SUCCEEDED,
            C.RESULT_BLOCKED: C.TASK_BLOCKED,
            C.RESULT_FAILED: C.TASK_FAILED,
        }[result.status]
        self.db.update_task(task["task_id"], status=task_status, lease_owner=None, lease_expires_at=None)
        self.db.add_event(run_id, "result_ingested", {
            "task_id": task["task_id"],
            "candidate_id": task["candidate_id"],
            "role": task["role"],
            "status": result.status,
            "new_evidence": len(inserted_ids),
            "duplicate_evidence": len(duplicate_ids),
            "rejected_evidence": len(rejected),
            "verdict": result.verdict,
        })
        self.logger.log(
            "result_ingested", task_id=task["task_id"], candidate_id=task["candidate_id"],
            role=task["role"], status=result.status, new_evidence=len(inserted_ids),
            duplicate_evidence=len(duplicate_ids), rejected_evidence=len(rejected),
            detail=f"result {result.status} ingested; new evidence {len(inserted_ids)}",
        )
        return {
            "status": "INGESTED",
            "new_evidence": len(inserted_ids),
            "duplicate_evidence": len(duplicate_ids),
            "rejected_evidence": rejected,
            "verdict": result.verdict,
        }

    def submit_result(self, run_id: str, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Ingest an externally produced result (e.g. real worker/manual result), with full validation."""
        run = self.load(run_id)
        task = self.db.get_task(task_id)
        if not task:
            raise OrchestratorError(f"task not found: {task_id}")
        if task["run_id"] != run_id:
            raise OrchestratorError("task does not belong to run")
        errors = schemas.validate_with_schema("result", payload)
        if errors:
            self.logger.log("result_invalid", task_id=task_id, errors=errors[:20], detail="external submit invalid schema")
            self.db.add_event(run_id, "result_invalid", {"task_id": task_id, "errors": errors[:20], "source": "submit"})
            # Invalid result must not silently leave a task RUNNING forever.
            if task["status"] in {C.TASK_PENDING, C.TASK_RUNNING}:
                self.db.update_task(task_id, status=C.TASK_FAILED, lease_owner=None, lease_expires_at=None)
            return {"status": "INVALID", "errors": errors}
        result = TaskResult(
            task_id=payload["task_id"],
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
            evidence_records=payload.get("evidence_records", []),
        )
        outcome = self._ingest_result(run, task, result)
        if outcome["status"] == "INGESTED":
            self.db.add_event(run_id, "result_submitted", {"task_id": task_id})
        return outcome

    # ------------------------- candidate evaluation -------------------------
    def _review_evidence(self, run_id: str, candidate_id: str) -> list[dict[str, Any]]:
        return [ev for ev in self.db.list_candidate_evidence(candidate_id)
                if ev["source_type"] == "other" and "review" in (ev.get("claim_ids") or [])]

    def _review_state(self, run_id: str, candidate_id: str) -> tuple[str | None, list[str]]:
        """Extract latest reviewer verdict via result payloads, not just synthetic text."""
        verdict = None
        notes: list[str] = []
        for result in self.db.list_results(run_id):
            task = self.db.get_task(result["task_id"])
            if not task or task["candidate_id"] != candidate_id or task["role"] != C.ROLE_REVIEWER:
                continue
            payload = result["payload"]
            if payload.get("verdict"):
                verdict = payload["verdict"]
                notes = list(payload.get("review_notes") or [])
            else:
                notes = list(payload.get("review_notes") or [])
        return verdict, notes

    def _economics_state(self, run_id: str, candidate_id: str) -> dict[str, Any]:
        latest = None
        for result in self.db.list_results(run_id):
            task = self.db.get_task(result["task_id"])
            if task and task["candidate_id"] == candidate_id and result["payload"].get("economics"):
                latest = result["payload"]["economics"]
        if latest:
            return scoring.compute_economics(
                price=latest.get("price"), variable_cost=latest.get("variable_cost"),
                fixed_cost=latest.get("fixed_cost"), assumptions=latest.get("assumptions"),
            )
        return scoring.compute_economics()

    def _hard_block_state(self, run_id: str, candidate_id: str) -> tuple[bool | None, str | None]:
        for result in reversed(self.db.list_results(run_id)):
            task = self.db.get_task(result["task_id"])
            if task and task["candidate_id"] == candidate_id and result["payload"].get("hard_block") is not None:
                return bool(result["payload"]["hard_block"]), result["payload"].get("hard_block_reason")
        return None, None

    def _evaluate_candidate(self, run: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
        run_id = run["run_id"]
        thresholds = run["config"].get("thresholds", {})
        weights = run["config"].get("scoring", {}).get("weights", C.DIMENSION_WEIGHTS)
        evidence = self.db.list_candidate_evidence(candidate["candidate_id"])
        review_verdict, review_notes = self._review_state(run_id, candidate["candidate_id"])
        approval_value = self._approval_state(run_id, candidate["candidate_id"])
        economics = self._economics_state(run_id, candidate["candidate_id"])
        hard_block, hard_block_reason = self._hard_block_state(run_id, candidate["candidate_id"])

        gate_result = G.evaluate_gates(
            evidence, thresholds=thresholds, review_verdict=review_verdict, review_notes=review_notes,
            approval=approval_value, economics=economics, hard_block=hard_block, hard_block_reason=hard_block_reason,
        )
        counts = gate_result["counts"]
        dims = scoring.heuristic_dimensions(
            problem_count=counts["problems"],
            source_groups=counts["source_groups"],
            ab_signals=counts["ab_signals"],
            market_evidence=counts["market"],
            technical_evidence=counts["technical"],
            economics_evidence=counts["economics"],
            counterexamples=counts["counterexamples"],
            economics_model=economics.get("price") is not None and economics.get("variable_cost") is not None,
        )
        gates_passed = all(
            gate["status"] in (C.GATE_PASS, C.GATE_PASS_WITH_LIMITS)
            for name, gate in gate_result["gates"].items() if name != "G6_human"
        )
        scorecard = scoring.compute_scorecard(
            dims, weights=weights, thresholds=thresholds, gates_passed=gates_passed,
            gate_failures=gate_result["hard_failures"],
        )
        decision = G.aggregate_decision(
            gates_result=gate_result, scorecard=scorecard, thresholds=thresholds,
            review_verdict=review_verdict, review_rationale="; ".join(review_notes),
        )
        decision["economics"] = economics
        return {
            "candidate_id": candidate["candidate_id"],
            "gates_result": gate_result,
            "scorecard": scorecard,
            "decision": decision,
            "review_verdict": review_verdict,
            "approval": approval_value,
        }

    def _approval_state(self, run_id: str, candidate_id: str) -> dict[str, Any]:
        run = self.load(run_id)
        report_hash = run.get("report_hash")
        if not report_hash:
            return {"present": False, "valid": False, "reason": "no_report_generated_yet"}
        approval = self.db.find_valid_approval(run_id, candidate_id, report_hash)
        if approval:
            return {"present": True, "valid": True, "approval_id": approval["approval_id"],
                    "report_hash": report_hash, "approver_note": approval.get("approver_note", "")}
        any_approval = [a for a in self.db.list_approvals(run_id) if a["candidate_id"] == candidate_id]
        if any_approval:
            return {"present": True, "valid": False, "reason": "report_hash_mismatch_or_revoked"}
        return {"present": False, "valid": False, "reason": "no_approval_for_candidate"}

    # ------------------------- dynamic feedback actions -------------------------
    def _enqueue_initial_tasks(self, run: dict[str, Any], candidate: dict[str, Any]) -> list[dict[str, Any]]:
        run_id = run["run_id"]
        created = []
        role_objectives = {
            C.ROLE_COLLECTOR: (
                f"Collect real user problem evidence for {candidate['candidate_id']} ({candidate['title']}) from imported snapshots",
                [f"What recurring problems do users report around {candidate['title']}?", "Which records are questions/help-seeking?"],
            ),
            C.ROLE_MARKET: (
                f"Investigate existing paid products, pricing and counterexamples for {candidate['title']} from archived reports",
                [f"What paid products or services exist for {candidate['title']}?", "Is there direct A/B paid evidence for this exact product?"],
            ),
            C.ROLE_TECHNICAL: (
                f"Assess required data fields, authorization and platform-rule feasibility for {candidate['title']} from archived reports",
                [f"Which data fields are needed for {candidate['title']} and how are they obtained?", "Are there compliance or platform-rule blockers?"],
            ),
        }
        for role, (objective, questions) in role_objectives.items():
            task, inserted = self._make_task(
                run_id, candidate["candidate_id"], role, objective, questions,
                round_no=1, proposed_by_task_id=None,
            )
            if inserted:
                self.logger.log("task_enqueued", task_id=task["task_id"], candidate_id=candidate["candidate_id"],
                                role=role, reason="initial_validation", detail=objective)
                self.db.add_event(run_id, "task_enqueued", {
                    "task_id": task["task_id"], "candidate_id": candidate["candidate_id"],
                    "role": role, "reason": "initial_validation",
                })
                created.append(task)
        return created

    def _candidate_progress(self, run_id: str, candidate_id: str) -> dict[str, Any]:
        """Count evidence-producing rounds and failed attempts for loop bounds."""
        tasks = self.db.list_tasks(run_id, candidate_id=candidate_id)
        results = [r for r in self.db.list_results(run_id) if r["task_id"] in {t["task_id"] for t in tasks}]
        return {
            "rounds": {role: self._role_call_count(run_id, role, candidate_id) for role in C.ROLES},
            "tasks": len(tasks),
            "results": len(results),
            "failed": sum(1 for t in tasks if t["status"] == C.TASK_FAILED),
            "blocked": sum(1 for t in tasks if t["status"] == C.TASK_BLOCKED),
        }

    def _feedback_after_results(self, run: dict[str, Any], candidate: dict[str, Any], evaluation: dict[str, Any]) -> list[dict[str, Any]]:
        """React to ingested results: add evidence, challenge, retry, or reject.

        Creates new tasks (with parent_task_id linking to the triggering task when
        known) and records decisions/events. Returns newly created tasks.
        """
        run_id = run["run_id"]
        candidate_id = candidate["candidate_id"]
        thresholds = run["config"].get("thresholds", {})
        max_rounds = int(thresholds.get("max_followup_rounds_per_candidate", 3))
        max_retries = int(thresholds.get("max_retries_per_task", 2))
        progress = self._candidate_progress(run_id, candidate_id)
        created: list[dict[str, Any]] = []
        gates_res = evaluation["gates_result"]
        gates = gates_res["gates"]
        decision = evaluation["decision"]
        counts = gates_res["counts"]
        evidence = self.db.list_candidate_evidence(candidate_id)

        # 1) Retry failed or blocked transitions where attempts remain.
        candidate_tasks = self.db.list_tasks(run_id, candidate_id=candidate_id)
        for task in candidate_tasks:
            if task["status"] not in {C.TASK_FAILED, C.TASK_BLOCKED}:
                continue
            if task["attempt"] > max_retries:
                continue
            # A candidate-level retry should not duplicate an already-pending/succeeded next attempt.
            later = [t for t in candidate_tasks if t["role"] == task["role"] and t["attempt"] == task["attempt"] + 1]
            if later:
                continue
            objective = task["objective"].replace(" [retry]", "") + " [retry]"
            new_task, inserted = self._make_task(
                run_id, candidate_id, task["role"], objective, task["questions"],
                evidence_refs=task["evidence_refs"], allowed_sources=task["allowed_sources"],
                parent_task_id=task["parent_task_id"] or task["task_id"], attempt=task["attempt"] + 1,
                round_no=progress["rounds"].get(task["role"], 1) + 1,
                proposed_by_task_id=task["task_id"],
            )
            if inserted:
                self.db.add_decision(
                    run_id, candidate_id, candidate["status"], candidate["status"], "RETRY",
                    reason=f"retry task {task['task_id']} after {task['status']} (attempt {task['attempt']} -> {task['attempt'] + 1})",
                    gap=task.get("objective", ""),
                    expected_evidence="valid schema result or explicit block",
                    stop_condition=f"max retries {max_retries}",
                )
                self.db.add_event(run_id, "feedback_retry", {
                    "candidate_id": candidate_id, "trigger_task_id": task["task_id"], "new_task_id": new_task["task_id"],
                })
                self.logger.log("feedback_retry", candidate_id=candidate_id, trigger_task_id=task["task_id"],
                                new_task_id=new_task["task_id"], detail=f"retry after {task['status']}")
                created.append(new_task)

        # 2) Reviewer veto / conditional -> challenge or rollback to VALIDATE with explicit gap.
        if evaluation["review_verdict"] in {C.VERDICT_VETO, C.VERDICT_CONDITIONAL}:
            review_tasks = [t for t in candidate_tasks if t["role"] == C.ROLE_REVIEWER]
            challenge_round = len(review_tasks) + 1
            if challenge_round <= max_rounds:
                parent = review_tasks[-1]["task_id"] if review_tasks else None
                objective = (
                    f"[CHALLENGE {challenge_round}] Independently challenge paid-demand and evidence quality for {candidate['title']}; "
                    "do not inherit researcher conclusions; verify whether A/B signals map to this exact product"
                )
                new_task, inserted = self._make_task(
                    run_id, candidate_id, C.ROLE_REVIEWER, objective,
                    [
                        "Which A/B signals map directly to this product rather than courses, generic SaaS or outsourcing?",
                        "What counterexamples or platform risks could defeat this opportunity?",
                        "Which specific new evidence would change the verdict?",
                    ],
                    evidence_refs=[ev["evidence_id"] for ev in evidence[:12]],
                    parent_task_id=parent, attempt=1, round_no=challenge_round,
                    proposed_by_task_id=parent,
                    constraints={"isolated_review": True, "evidence_refs_only": True, "do_not_inherit_researcher_conclusions": True},
                )
                if inserted:
                    self._record_rollback_or_challenge(run, candidate, C.VALIDATING, "CHALLENGE",
                                                       reason=f"independent reviewer verdict {evaluation['review_verdict']}; challenge round {challenge_round}",
                                                       gap="paid-demand evidence mapping / counterexamples",
                                                       expected_evidence="direct A/B mapping, counterexample sampling, platform risk assessment",
                                                       stop_condition=f"challenge rounds <= {max_rounds} or veto upheld",
                                                       trigger_task_id=parent, new_task=new_task)
                    created.append(new_task)

        # 3) G1/G2 gaps -> follow-up evidence tasks (bounded rounds).
        g1 = gates["G1_demand"]["status"]
        g2 = gates["G2_commercial"]["status"]
        g4 = gates["G4_economics"]["status"]
        need_evidence = (
            g1 in {C.GATE_FAIL, C.GATE_UNKNOWN}
            or g2 in {C.GATE_FAIL, C.GATE_CONDITIONAL}
            or g4 in {C.GATE_UNKNOWN, C.GATE_CONDITIONAL}
            or not gates_res["gates"]["G2_commercial"]["details"].get("market_evidence")
            or not gates_res["gates"]["G2_commercial"]["details"].get("counterexamples")
        )

        # 3a) Collector follow-up for problem coverage (e.g. cross-platform gap).
        collector_rounds = progress["rounds"].get(C.ROLE_COLLECTOR, 0)
        if (g1 in {C.GATE_FAIL, C.GATE_UNKNOWN} or counts["problems"] < int(thresholds.get("g1_min_distinct_problems", 5))) and collector_rounds < max_rounds:
            parent = self._last_task_id(run_id, candidate_id, C.ROLE_COLLECTOR)
            new_task, inserted = self._make_task(
                run_id, candidate_id, C.ROLE_COLLECTOR,
                f"[FOLLOWUP {collector_rounds + 1}] Fill G1 demand gap for {candidate['title']}: collect additional distinct problem records across platforms",
                ["Which additional distinct user problems exist?", "Are there comments/questions adding independent source groups?"],
                evidence_refs=[ev["evidence_id"] for ev in evidence[:15]],
                parent_task_id=parent, round_no=collector_rounds + 1, proposed_by_task_id=parent,
            )
            if inserted:
                _cand_status = self.db.get_candidate(candidate["candidate_id"])["status"]
                self._record_rollback_or_challenge(run, candidate, _cand_status, "ROLLBACK",
                                                   reason=f"G1 demand gap: {g1}; distinct problems {counts['problems']}",
                                                   gap=f"distinct_problems={counts['problems']} < {thresholds.get('g1_min_distinct_problems', 5)}",
                                                   expected_evidence="additional deduplicated real problem records and independent source groups",
                                                   stop_condition=f"max followup rounds {max_rounds}",
                                                   trigger_task_id=parent, new_task=new_task)
                created.append(new_task)

        # 3b) Market follow-up when A/B direct signals or counterexamples are missing.
        market_rounds = progress["rounds"].get(C.ROLE_MARKET, 0)
        if (g2 in {C.GATE_FAIL, C.GATE_CONDITIONAL} or counts["ab_signals"] < int(thresholds.get("g2_min_ab_signals", 2))) and market_rounds < max_rounds:
            parent = self._last_task_id(run_id, candidate_id, C.ROLE_MARKET)
            new_task, inserted = self._make_task(
                run_id, candidate_id, C.ROLE_MARKET,
                f"[FOLLOWUP {market_rounds + 1}] Fill G2 paid-evidence gap for {candidate['title']}: map each A/B signal to the exact product, find counterexamples and prices",
                ["Do any A/B signals map directly to this product?", "What do paid alternatives charge and why do users complain?"],
                evidence_refs=[ev["evidence_id"] for ev in evidence[:15]],
                parent_task_id=parent, round_no=market_rounds + 1, proposed_by_task_id=parent,
            )
            if inserted:
                _cand_status = self.db.get_candidate(candidate["candidate_id"])["status"]
                self._record_rollback_or_challenge(run, candidate, _cand_status, "ROLLBACK",
                                                   reason=f"G2 commercial gap: {g2}; A/B direct signals {counts['ab_signals']}",
                                                   gap="direct A/B paid signals mapped to this product or counterexamples",
                                                   expected_evidence="direct paid mapping, competitor pricing, user complaints/alternatives",
                                                   stop_condition=f"max followup rounds {max_rounds}",
                                                   trigger_task_id=parent, new_task=new_task)
                created.append(new_task)

        # 3c) Technical / economics follow-up when missing.
        tech_rounds = progress["rounds"].get(C.ROLE_TECHNICAL, 0)
        if (gates["G3_technical"]["status"] in {C.GATE_UNKNOWN, C.GATE_CONDITIONAL}
                or g4 in {C.GATE_UNKNOWN, C.GATE_CONDITIONAL}) and tech_rounds < max_rounds:
            parent = self._last_task_id(run_id, candidate_id, C.ROLE_TECHNICAL)
            new_task, inserted = self._make_task(
                run_id, candidate_id, C.ROLE_TECHNICAL,
                f"[FOLLOWUP {tech_rounds + 1}] Fill G3/G4 gaps for {candidate['title']}: verify required fields, authorization, platform rules and cost/price ranges",
                ["Which exact fields are needed and can they be legally obtained?", "What are price, variable cost and fixed cost ranges?"],
                evidence_refs=[ev["evidence_id"] for ev in evidence[:15]],
                parent_task_id=parent, round_no=tech_rounds + 1, proposed_by_task_id=parent,
            )
            if inserted:
                _cand_status = self.db.get_candidate(candidate["candidate_id"])["status"]
                self._record_rollback_or_challenge(run, candidate, _cand_status, "ROLLBACK",
                                                   reason=f"G3/G4 gap: technical={gates['G3_technical']['status']}, economics={g4}",
                                                   gap="technical boundaries or economics estimate",
                                                   expected_evidence="field/authorization/rule analysis and price-cost estimates with assumptions",
                                                   stop_condition=f"max followup rounds {max_rounds}",
                                                   trigger_task_id=parent, new_task=new_task)
                created.append(new_task)

        # 3d) Independent review: once a candidate has no pending work and has not been reviewed,
        # dispatch an isolated reviewer task (G5).
        pending_for_candidate = [
            t for t in self.db.list_tasks(run_id, candidate_id=candidate_id)
            if t["status"] in {C.TASK_PENDING, C.TASK_RUNNING}
        ]
        reviewer_tasks = [t for t in candidate_tasks if t["role"] == C.ROLE_REVIEWER]
        if not pending_for_candidate and not created and not reviewer_tasks and counts["evidence_total"] > 0:
            parent = None
            new_task, inserted = self._make_task(
                run_id, candidate_id, C.ROLE_REVIEWER,
                f"Independent review of {candidate['title']}: verify key evidence, counterexamples, platform risk and scoring",
                [
                    "Are G1/G2 claims supported by primary evidence rather than secondary reports?",
                    "What counterexamples, platform risks or paid-mapping failures exist?",
                    "Is the score justified or should the candidate be rejected / sent back for more evidence?",
                ],
                evidence_refs=[ev["evidence_id"] for ev in evidence[:20]],
                parent_task_id=parent, round_no=1,
                constraints={"isolated_review": True, "evidence_refs_only": True,
                             "do_not_inherit_researcher_conclusions": True},
            )
            if inserted:
                self.db.add_event(run_id, "feedback_task", {
                    "candidate_id": candidate_id, "trigger_task_id": None, "new_task_id": new_task["task_id"],
                    "role": C.ROLE_REVIEWER, "action": "CHALLENGE", "round": 1,
                    "reason": "all candidate initial evidence collected; independent review is required before DECIDE",
                    "gap": "independent review not completed",
                    "expected_evidence": "reviewer verdict (PASS/CONDITIONAL/VETO) with counterexamples",
                    "stop_condition": "reviewer verdict recorded or rounds exhausted",
                })
                self.logger.log("feedback_task", candidate_id=candidate_id, new_task_id=new_task["task_id"],
                                action="CHALLENGE", role=C.ROLE_REVIEWER, detail="enqueue independent review")
                created.append(new_task)

        # 4) No-progress guard: too many rounds without new evidence -> pause candidate.
        if not created and need_evidence:
            self.db.add_event(run_id, "no_feedback_tasks", {
                "candidate_id": candidate_id, "reason": "round caps reached or no unmet bounded gap",
                "progress": progress,
            })
            if candidate["status"] not in {C.PAUSED, C.BLOCKED, C.REJECTED}:
                self.db.add_decision(
                    run_id, candidate_id, candidate["status"], candidate["status"], "PAUSE",
                    reason="no-progress limit: feedback rounds exhausted without closing gates",
                    gap="; ".join(decision.get("reasons", []))[:500],
                    expected_evidence="new primary evidence outside imported snapshots",
                    stop_condition="human decision or new authorized data source",
                )
                self.db.add_event(run_id, "no_progress_pause", {"candidate_id": candidate_id})

        return created

    def _last_task_id(self, run_id: str, candidate_id: str, role: str) -> str | None:
        tasks = [t for t in self.db.list_tasks(run_id, candidate_id=candidate_id) if t["role"] == role]
        return tasks[-1]["task_id"] if tasks else None

    def _record_rollback_or_challenge(
        self, run: dict[str, Any], candidate: dict[str, Any], target_status: str, action: str, *,
        reason: str, gap: str, expected_evidence: str, stop_condition: str,
        trigger_task_id: str | None, new_task: dict[str, Any],
    ) -> None:
        run_id = run["run_id"]
        if not (gap and expected_evidence and stop_condition):
            raise OrchestratorError("feedback rollback must record gap, expected_evidence and stop_condition")
        self.db.add_decision(
            run_id, candidate["candidate_id"], candidate["status"], target_status, action,
            reason=reason, gap=gap, expected_evidence=expected_evidence, stop_condition=stop_condition,
        )
        self.db.add_event(run_id, "feedback_task", {
            "candidate_id": candidate["candidate_id"],
            "trigger_task_id": trigger_task_id,
            "new_task_id": new_task["task_id"],
            "role": new_task["role"],
            "action": action,
            "round": new_task["attempt"],
            "reason": reason,
            "gap": gap,
            "expected_evidence": expected_evidence,
            "stop_condition": stop_condition,
        })
        self.logger.log("feedback_task", candidate_id=candidate["candidate_id"], trigger_task_id=trigger_task_id,
                        new_task_id=new_task["task_id"], action=action, role=new_task["role"], detail=reason)
        # Reflect status on the candidate via legal transitions.
        current = self.db.get_candidate(candidate["candidate_id"])
        if not current:
            return
        if current["status"] in {C.DISCOVERED, C.DECIDED} and target_status == C.VALIDATING:
            target_status = C.VALIDATING
        elif current["status"] == C.VALIDATING and target_status == C.DISCOVERED:
            pass
        if current["status"] != target_status and SM.can_transition_candidate(current["status"], target_status):
            self.db.transition_candidate(
                candidate["candidate_id"], target_status, reason=reason, gap=gap,
                expected_evidence=expected_evidence, stop_condition=stop_condition,
                action=action if action in {"ROLLBACK"} else "CHALLENGE",
            )

    # ------------------------- main loop -------------------------
    def run(
        self,
        run_id: str,
        *,
        adapter_name: str | None = None,
        max_steps: int | None = None,
        poll_interval: float = 0.0,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        run = self.load(run_id)
        if run["stage"] in C.TERMINAL_RUN_STAGES:
            return {"run_id": run_id, "stage": run["stage"], "status": "already_terminal", "steps": 0}
        if run["stage"] in {C.PAUSED, C.BLOCKED}:
            self.db.transition_run(run_id, C.DISCOVER, gap="resume", expected_evidence="continue open tasks", stop_condition="gates closed or budget exhausted")
        adapter = self._adapter(run, adapter_name)
        run = self.load(run_id)
        thresholds = run["config"].get("thresholds", {})
        max_tasks = min(
            int(thresholds.get("max_tasks_per_run", 80)),
            int(run["budget"].get("max_tasks", 80)),
        )
        run_deadline = (parse_iso(run.get("created_at")) or utcnow()).timestamp() + int(
            thresholds.get("run_timeout_seconds", 7200)
        )

        # Reconcile in-flight leases before looping.
        expired = self.db.release_or_expire_leases(run_id)
        if expired:
            self.db.add_event(run_id, "leases_expired", {"task_ids": expired})
            self.logger.log("leases_expired", task_ids=expired, detail=f"{len(expired)} expired leases recovered")

        candidates = self.db.list_candidates(run_id)
        if not candidates:
            candidates = self.create_candidates(run_id)
        if not self.db.list_tasks(run_id):
            for cand in candidates:
                self._enqueue_initial_tasks(run, cand)

        def _pending_tasks() -> list[dict[str, Any]]:
            """Pending tasks; if none, run feedback for idle candidates (e.g. enqueue review)."""
            pending_now = self.db.list_tasks(run_id, status=C.TASK_PENDING)
            if pending_now:
                return pending_now
            run_now = self.load(run_id)
            for cand in self.db.list_candidates(run_id):
                if (self.db.list_tasks(run_id, status=C.TASK_RUNNING, candidate_id=cand["candidate_id"])
                        or self.db.list_tasks(run_id, status=C.TASK_PENDING, candidate_id=cand["candidate_id"])):
                    continue
                evaluation = self._evaluate_candidate(run_now, cand)
                self._feedback_after_results(run_now, cand, evaluation)
            return self.db.list_tasks(run_id, status=C.TASK_PENDING)

        steps = 0
        dispatched = 0
        feedback_created = 0
        while max_steps is None or steps < max_steps:
            steps += 1
            run = self.load(run_id)
            if run["stage"] in C.TERMINAL_RUN_STAGES:
                break
            if utcnow().timestamp() > run_deadline:
                self.db.add_decision(run_id, None, run["stage"], C.PAUSED, "PAUSE",
                                     reason="run timeout reached (120m default)",
                                     gap="run timeout", expected_evidence="resume with valid budget", stop_condition="run timeout")
                self.db.update_run(run_id, stage=C.PAUSED)
                break
            if len(self.db.list_tasks(run_id)) >= max_tasks:
                self.db.add_decision(run_id, None, run["stage"], C.PAUSED, "PAUSE",
                                     reason=f"max_tasks_per_run={max_tasks} reached",
                                     gap="task cap", expected_evidence="human review before more tasks", stop_condition="max_tasks_per_run")
                self.db.update_run(run_id, stage=C.PAUSED)
                break
            if not self._can_spend(run, tasks_needed=0):
                self.db.add_decision(run_id, None, run["stage"], C.PAUSED, "PAUSE",
                                     reason="budget exhausted or reserved for review",
                                     gap="budget", expected_evidence="budget increase approval", stop_condition="budget limit")
                self.db.update_run(run_id, stage=C.PAUSED)
                self.logger.info("budget_paused", detail="budget exhausted; run paused", run_id=run_id)
                break

            pending = _pending_tasks()
            if not pending:
                # Re-evaluate all candidates and run feedback to grow new tasks if gaps remain.
                new_any = []
                for cand in self.db.list_candidates(run_id):
                    evaluation = self._evaluate_candidate(run, cand)
                    new_tasks = self._feedback_after_results(run, cand, evaluation)
                    new_any.extend(new_tasks)
                feedback_created += len(new_any)
                if not new_any:
                    break
                continue

            # Respect max concurrency per wave.
            concurrency = int(thresholds.get("max_concurrency", 3))
            wave = pending[:concurrency]
            for task in wave:
                if dry_run:
                    self.logger.log("dry_run_dispatch", task_id=task["task_id"], role=task["role"],
                                    detail=f"dry-run: would dispatch {task['candidate_id']}/{task['role']}")
                    self.db.update_task(task["task_id"], status=C.TASK_CANCELLED)
                    dispatched += 1
                    continue
                if not self._can_spend(self.load(run_id), tasks_needed=0):
                    self.db.add_decision(run_id, None, run["stage"], C.PAUSED, "PAUSE",
                                         reason="budget became insufficient before dispatch", gap="budget",
                                         expected_evidence="budget approval", stop_condition="budget")
                    self.db.update_run(run_id, stage=C.PAUSED)
                    return {"run_id": run_id, "stage": C.PAUSED, "steps": steps, "dispatched": dispatched,
                            "feedback_created": feedback_created, "paused": "budget"}
                if not self.db.claim_task(task["task_id"], owner=adapter.name, lease_seconds=int(thresholds.get("task_timeout_seconds", 1200))):
                    continue
                cand_before = self.db.get_candidate(task["candidate_id"])
                if cand_before and cand_before["status"] == C.DISCOVERED:
                    self.db.transition_candidate(
                        cand_before["candidate_id"], C.VALIDATING,
                        reason="initial validation tasks dispatched",
                        gap="evidence not yet validated", expected_evidence="task results with provenance",
                        stop_condition="all initial tasks return or fail", action="DISPATCH",
                    )
                dispatched += 1
                self.logger.log("dispatch", task_id=task["task_id"], adapter=adapter.name,
                                role=task["role"], candidate_id=task["candidate_id"], detail=task["objective"])
                self.db.add_event(run_id, "task_dispatched", {
                    "task_id": task["task_id"], "adapter": adapter.name, "role": task["role"],
                    "candidate_id": task["candidate_id"],
                })
                context = self._adapter_context(run, task)
                try:
                    result = adapter.execute(task, context)
                except Exception as exc:  # adapter crash -> FAILED, orchestrator continues
                    result = TaskResult(task_id=task["task_id"], status=C.RESULT_FAILED,
                                        error=f"adapter exception: {type(exc).__name__}: {exc}",
                                        usage={"tokens": 0, "cost_usd": 0.0, "wall_seconds": 0.0})
                # Idempotency: ignore duplicate results for already-succeeded tasks.
                existing = self.db.get_result(task["task_id"])
                if existing is None:
                    outcome = self._ingest_result(run, task, result)
                else:
                    outcome = {"status": "DUPLICATE", "new_evidence": 0}
                # Re-evaluate the candidate right after its result arrives -> dynamic feedback.
                cand = self.db.get_candidate(task["candidate_id"])
                run_now = self.load(run_id)
                if cand and outcome.get("status") in {"INGESTED", "DUPLICATE"}:
                    evaluation = self._evaluate_candidate(run_now, cand)
                    new_tasks = self._feedback_after_results(run_now, cand, evaluation)
                    feedback_created += len(new_tasks)
                if poll_interval:
                    time.sleep(poll_interval)

            # Stage transition check after each wave.
            run = self.load(run_id)
            self._advance_stage(run_id, run)

        # Final evaluation + reporting stage transitions.
        self._finalize_run(run_id)
        final = self.load(run_id)
        self.db.update_run(run_id, budget_used_json=self._budget_used(final))
        return {
            "run_id": run_id,
            "domain": final["domain"],
            "stage": final["stage"],
            "steps": steps,
            "dispatched": dispatched,
            "feedback_created": feedback_created,
            "tasks": len(self.db.list_tasks(run_id)),
            "results": len(self.db.list_results(run_id)),
            "evidence": self.db.count_evidence(run_id),
            "adapter": adapter.name,
            "mock": adapter.is_mock,
        }

    def _adapter_context(self, run: dict[str, Any], task: dict[str, Any]) -> dict[str, Any]:
        candidate = self.db.get_candidate(task["candidate_id"]) or {}
        counts: dict[str, Any] = {}
        if task["role"] == C.ROLE_REVIEWER:
            evaluation = self._evaluate_candidate(run, candidate)
            counts = evaluation["gates_result"]["counts"]
        context = {
            "run": run,
            "candidate": candidate,
            "calls_for_role": self._role_call_count(run["run_id"], task["role"], task["candidate_id"]) - 1,
            "round": self._role_call_count(run["run_id"], task["role"], task["candidate_id"]),
            "counts": counts,
        }
        if task["role"] == C.ROLE_REVIEWER:
            evaluation = self._evaluate_candidate(run, candidate)
            context["counts"] = evaluation["gates_result"]["counts"]
            context["ab_signals"] = evaluation["gates_result"]["counts"]["ab_signals"]
        return context

    def _advance_stage(self, run_id: str, run: dict[str, Any]) -> None:
        """Move run stage along the legal path according to progress."""
        candidates = self.db.list_candidates(run_id)
        if not candidates:
            return
        tasks = self.db.list_tasks(run_id)
        results = self.db.list_results(run_id)
        pending = [t for t in tasks if t["status"] in {C.TASK_PENDING, C.TASK_RUNNING}]
        if pending:
            return
        stage = run["stage"]
        has_evidence = bool(results)
        if stage == C.DISCOVER and has_evidence:
            self.db.transition_run(run_id, C.CLUSTER, gap="clustering", expected_evidence="cluster analysis", stop_condition="all candidates clustered")
            stage = C.CLUSTER
        if stage == C.CLUSTER:
            self.db.transition_run(run_id, C.VALIDATE, gap="validation", expected_evidence="G1-G4 evidence", stop_condition="gates evaluated")
            stage = C.VALIDATE
        if stage == C.VALIDATE:
            reviews_done = any(t["role"] == C.ROLE_REVIEWER and t["status"] == C.TASK_SUCCEEDED for t in tasks)
            if reviews_done:
                pass
        self.logger.log("stage_check", stage=stage, pending=len(pending), results=len(results),
                        detail=f"stage {stage} with {len(results)} results and {len(pending)} pending")

    def _finalize_run(self, run_id: str) -> None:
        """Drive the run through REVIEW / DECIDE and settle WAIT_APPROVAL / REJECTED."""
        run = self.load(run_id)
        if run["stage"] in C.TERMINAL_RUN_STAGES:
            return
        candidates = self.db.list_candidates(run_id)
        if not candidates:
            return
        # Wait for any still-running/pending tasks; resume() handles them.
        if self.db.list_tasks(run_id, status=C.TASK_PENDING) or self.db.list_tasks(run_id, status=C.TASK_RUNNING):
            return

        # Walk the run stage to DECIDE (never skip to WAIT_APPROVAL before evaluation).
        for target in (C.CLUSTER, C.VALIDATE, C.REVIEW, C.DECIDE):
            current = self.load(run_id)["stage"]
            if current in C.TERMINAL_RUN_STAGES:
                return
            if current == target:
                continue
            if not SM.can_transition_run(current, target):
                path = SM.path_to_run(current, target)
            else:
                path = [target]
            for step in path:
                if SM.can_transition_run(self.load(run_id)["stage"], step):
                    self.db.transition_run(
                        run_id, step, gap="stage progression",
                        expected_evidence="gate and decision records", stop_condition="all candidates decided",
                    )

        # Evaluate every candidate and persist decisions + scores.
        run = self.load(run_id)
        all_rejected = True
        any_wait_approval = False
        for cand in self.db.list_candidates(run_id):
            evaluation = self._evaluate_candidate(run, cand)
            decision = evaluation["decision"]
            scorecard = evaluation["scorecard"]
            rec = decision["recommendation"]
            self.db.update_candidate(cand["candidate_id"], score_json=scorecard, decision_json=decision)
            cur = self.db.get_candidate(cand["candidate_id"])

            if rec in {C.REJECTED, "NO_GO"} or decision["next_action"] == "REJECT":
                path = SM.path_to_candidate(cur["status"], C.REJECTED)
                for step in path:
                    if step == C.REJECTED:
                        self.db.transition_candidate(
                            cand["candidate_id"], C.REJECTED,
                            reason="; ".join(decision["reasons"]) or "NO-GO",
                            gap="hard gate failed or score below threshold",
                            expected_evidence="none under current evidence",
                            stop_condition="rejected", action="REJECT",
                        )
                    elif SM.can_transition_candidate(self.db.get_candidate(cand["candidate_id"])["status"], step):
                        self.db.transition_candidate(cand["candidate_id"], step, reason="decision evaluated", action="EVIDENCE")
                continue

            all_rejected = False
            if rec in {"WAIT_APPROVAL", "GO"} or decision["next_action"] == "WAIT_APPROVAL":
                any_wait_approval = True
                path = SM.path_to_candidate(cur["status"], C.WAIT_APPROVAL)
                for step in path:
                    if step == C.WAIT_APPROVAL:
                        self.db.transition_candidate(
                            cand["candidate_id"], C.WAIT_APPROVAL,
                            reason="; ".join(decision["reasons"]) or "gates passed; awaiting human approval",
                            gap="human approval", expected_evidence="candidate+report hash approval",
                            stop_condition="human decision", action="WAIT_APPROVAL",
                        )
                    elif SM.can_transition_candidate(self.db.get_candidate(cand["candidate_id"])["status"], step):
                        self.db.transition_candidate(cand["candidate_id"], step, reason="decision evaluated", action="EVIDENCE")
            else:
                # Evidence gaps remain: record DECIDED with next_action; no rejection, no MVP.
                path = SM.path_to_candidate(cur["status"], C.DECIDED)
                for step in path:
                    if SM.can_transition_candidate(self.db.get_candidate(cand["candidate_id"])["status"], step):
                        self.db.transition_candidate(
                            cand["candidate_id"], step,
                            reason="; ".join(decision["reasons"]) or "validation incomplete",
                            gap="; ".join(decision.get("gate_failures", []))[:500],
                            expected_evidence="new primary evidence", stop_condition="human decision",
                            action="EVIDENCE",
                        )

        # Settle run stage from candidate outcomes.
        run = self.load(run_id)
        if run["stage"] == C.PAUSED:
            return
        if all_rejected:
            target = C.REJECTED
            for step in SM.path_to_run(run["stage"], target):
                if SM.can_transition_run(self.load(run_id)["stage"], step):
                    self.db.transition_run(run_id, step, gap="all candidates rejected",
                                           expected_evidence="new independent evidence", stop_condition="run rejected")
        elif any_wait_approval:
            for step in SM.path_to_run(run["stage"], C.WAIT_APPROVAL):
                if SM.can_transition_run(self.load(run_id)["stage"], step):
                    self.db.transition_run(run_id, step, gap="human approval gate",
                                           expected_evidence="candidate+report hash approval",
                                           stop_condition="human decision")

    # ------------------------- resume / approve / status -------------------------
    def resume(self, run_id: str, *, adapter_name: str | None = None, max_steps: int | None = None) -> dict[str, Any]:
        run = self.load(run_id)
        if run["stage"] in C.TERMINAL_RUN_STAGES:
            return {"run_id": run_id, "stage": run["stage"], "status": "terminal"}
        expired = self.db.release_or_expire_leases(run_id)
        if expired:
            self.db.add_event(run_id, "leases_expired_on_resume", {"task_ids": expired})
        # Do not duplicate already-delivered results; pending tasks and retries are handled by run().
        self._suppress_events = False
        return self.run(run_id, adapter_name=adapter_name, max_steps=max_steps)

    def status(self, run_id: str) -> dict[str, Any]:
        run = self.load(run_id)
        candidates = self.db.list_candidates(run_id)
        tasks = self.db.list_tasks(run_id)
        results = self.db.list_results(run_id)
        evidence = self.db.list_evidence(run_id)
        decisions = self.db.list_decisions(run_id)
        events = self.db.list_events(run_id)
        pending = [t for t in tasks if t["status"] == C.TASK_PENDING]
        running = [t for t in tasks if t["status"] == C.TASK_RUNNING]
        blocked_tasks = [t for t in tasks if t["status"] == C.TASK_BLOCKED]
        approvals = self.db.list_approvals(run_id)
        eval_summary = []
        for cand in candidates:
            ev = self._evaluate_candidate(run, cand)
            eval_summary.append({
                "candidate_id": cand["candidate_id"],
                "title": cand["title"],
                "status": cand["status"],
                "recommendation": ev["decision"]["recommendation"],
                "next_action": ev["decision"]["next_action"],
                "score": ev["scorecard"].get("score"),
                "coverage": ev["scorecard"].get("coverage"),
                "gates": {k: v["status"] for k, v in ev["gates_result"]["gates"].items()},
            })
        return {
            "run_id": run_id,
            "domain": run["domain"],
            "stage": run["stage"],
            "status": run["status"],
            "report_hash": run.get("report_hash"),
            "budget": run["budget"],
            "budget_used": self._budget_used(run),
            "tasks": {
                "total": len(tasks),
                "pending": len(pending),
                "running": len(running),
                "succeeded": sum(1 for t in tasks if t["status"] == C.TASK_SUCCEEDED),
                "failed": sum(1 for t in tasks if t["status"] == C.TASK_FAILED),
                "blocked": len(blocked_tasks),
                "cancelled": sum(1 for t in tasks if t["status"] == C.TASK_CANCELLED),
            },
            "results": len(results),
            "evidence": len(evidence),
            "evidence_real": sum(1 for e in evidence if not e.get("mock")),
            "evidence_mock": sum(1 for e in evidence if e.get("mock")),
            "blocked_tasks": [{"task_id": t["task_id"], "role": t["role"], "candidate_id": t["candidate_id"], "objective": t["objective"]} for t in blocked_tasks],
            "approvals": [{"approval_id": a["approval_id"], "candidate_id": a["candidate_id"], "report_hash": a["report_hash"]} for a in approvals],
            "decisions": len(decisions),
            "events": len(events),
            "candidates": eval_summary,
            "next_steps": self._next_steps(run, eval_summary, pending),
        }

    def _next_steps(self, run: dict[str, Any], eval_summary: list[dict[str, Any]], pending: list[dict[str, Any]]) -> list[str]:
        steps: list[str] = []
        if run["stage"] in C.TERMINAL_RUN_STAGES:
            steps.append(f"run {run['stage']}; no further automatic action")
        if pending:
            steps.append(f"resume to process {len(pending)} pending task(s)")
        for item in eval_summary:
            if item["status"] == C.WAIT_APPROVAL:
                steps.append(f"await human approval for {item['candidate_id']} with report hash {run.get('report_hash')}")
            elif item["recommendation"] == C.REJECTED:
                steps.append(f"{item['candidate_id']} rejected: {', '.join(item['gates'].keys())} evaluated; no launch")
            elif item["status"] in {C.REJECTED, C.CLOSED}:
                continue
            else:
                steps.append(f"{item['candidate_id']} {item['status']}: {item['next_action']} (score {item['score']}, coverage {item['coverage']})")
        return steps

    def approve(self, run_id: str, candidate_id: str, report_hash: str, *, approver_note: str = "", allow_missing_report: bool = False) -> dict[str, Any]:
        """Record human approval for a specific candidate + report hash.

        This CLI convention is NOT a security boundary. Refuses:
          - candidate not found / not in WAIT_APPROVAL
          - report hash mismatch or missing
          - hard gate failures (G3 etc.)
        Approval never automatically enters MVP; it only authorizes the gate.
        """
        run = self.load(run_id)
        cand = self.db.get_candidate(candidate_id)
        if not cand or cand["run_id"] != run_id:
            return {"approved": False, "reason": f"candidate not found in run: {candidate_id}"}
        if not report_hash:
            return {"approved": False, "reason": "report_hash is required for approval"}
        if not run.get("report_hash"):
            return {"approved": False, "reason": "run has no generated report hash; run `ode report` first"}
        if run["report_hash"] != report_hash:
            return {"approved": False, "reason": f"report hash mismatch: expected {run['report_hash']}, got {report_hash}"}
        if cand["status"] != C.WAIT_APPROVAL:
            return {"approved": False, "reason": f"candidate {candidate_id} is {cand['status']}, not WAIT_APPROVAL; approval refused"}
        evaluation = self._evaluate_candidate(run, cand)
        gates = evaluation["gates_result"]["gates"]
        failed_hard = [name for name in G.HARD_GATES if gates[name]["status"] == C.GATE_FAIL]
        if failed_hard:
            return {"approved": False, "reason": f"hard gate failed: {failed_hard}; approval refused"}
        # Ensure candidate isn't being approved with unresolved blocking gates other than G6.
        blocking = [
            name for name, gate in gates.items()
            if name != "G6_human" and gate["status"] not in {C.GATE_PASS, C.GATE_PASS_WITH_LIMITS}
        ]
        if blocking:
            return {"approved": False, "reason": f"candidate has unresolved gates {blocking}; approval refused"}
        approval = self.db.add_approval(run_id, candidate_id, report_hash, approver_note=approver_note, scope={
            "candidate_id": candidate_id,
            "evidence_version": evaluation["gates_result"]["evidence_version"],
            "report_hash": report_hash,
            "approved_at": iso(),
            "note": "CLI convention only; not an authenticated identity boundary",
        })
        self.db.add_decision(
            run_id, candidate_id, C.WAIT_APPROVAL, C.APPROVED, "APPROVE",
            reason=f"human approval recorded: {approver_note}"[:500], report_hash=report_hash,
            evidence_ids=[e["evidence_id"] for e in self.db.list_candidate_evidence(candidate_id)],
        )
        self.db.transition_candidate(candidate_id, C.APPROVED, reason="human approval recorded", action="APPROVE")
        self.db.add_event(run_id, "approval_recorded", {"candidate_id": candidate_id, "approval_id": approval["approval_id"], "report_hash": report_hash})
        self.logger.log("approval", candidate_id=candidate_id, approval_id=approval["approval_id"], detail="approval recorded; MVP not auto-started")
        return {"approved": True, "approval": approval, "note": "candidate moved to APPROVED; commercial MVP is NOT started automatically"}


def _timedelta(*, seconds: int):
    import datetime as _dt
    return _dt.timedelta(seconds=seconds)

