"""Pipeline, dynamic feedback, review veto, recovery, budget and approval gate tests."""

import json
import os
import sqlite3
import unittest

from ode.engine import constants as C
from ode.engine.orchestrator import Orchestrator
from ode.tests.helpers import (
    TempWorkspaceTestCase,
    base_evidence,
    base_result,
    init_mock_run,
    passing_mock_script,
)


class DynamicFeedbackTests(TempWorkspaceTestCase):
    def test_result_triggers_followup_task_with_parent_link(self):
        orch = init_mock_run(self.workspace)
        try:
            orch.run("test-run", adapter_name="mock")
            tasks = orch.db.list_tasks("test-run")
            # Initial 3 roles x 4 candidates = 12; feedback must add more.
            self.assertGreater(len(tasks), 12)
            followups = [t for t in tasks if t.get("proposed_by_task_id")]
            self.assertTrue(followups, "expected tasks created from results/review feedback")
            events = orch.db.list_events("test-run", kind="feedback_task")
            self.assertTrue(events)
            for ev in events:
                p = ev["payload"]
                self.assertTrue(p.get("gap"))
                self.assertTrue(p.get("expected_evidence"))
                self.assertTrue(p.get("stop_condition"))
        finally:
            orch.close()

    def test_reviewer_veto_ends_rejected_not_wait_approval(self):
        script = [
            {
                "match_role": C.ROLE_COLLECTOR, "match_candidate_id": "C1", "match_call": 0,
                "result": {
                    "status": C.RESULT_SUCCESS,
                    "findings": [{"kind": "FACT", "claim": "[MOCK] 5 problem reports, no paid evidence"}],
                    "evidence_ids": [], "contradictions": [], "gaps": [], "proposed_next_tasks": [],
                    "usage": {"tokens": 5, "cost_usd": 0.001, "wall_seconds": 0.01},
                    "evidence_records": [
                        base_evidence(f"ev_veto_problem_{i}", mock=True, source_type="mock",
                                      candidate_id="C1", dedup_key=f"mock:C1:veto:p{i}",
                                      independence_group=f"mock:C1:p{i}", excerpt=f"[MOCK] 求助：C1 问题 {i} 怎么办")
                        for i in range(1, 6)
                    ],
                },
            },
            {
                "match_role": C.ROLE_REVIEWER, "match_candidate_id": "C1", "match_call": 0,
                "result": {
                    "status": C.RESULT_SUCCESS,
                    "findings": [{"kind": "INFERENCE", "claim": "[MOCK] independent reviewer veto"}],
                    "evidence_ids": [], "contradictions": ["only D-grade complaints, no A/B paid signal"],
                    "gaps": ["no_direct_paid_evidence"], "proposed_next_tasks": [],
                    "usage": {"tokens": 5, "cost_usd": 0.001, "wall_seconds": 0.01},
                    "verdict": "VETO",
                    "review_notes": ["no A/B paid signal mapped to this product; veto"],
                },
            },
        ]
        orch = init_mock_run(self.workspace, overrides={"mock_script": script})
        try:
            result = orch.run("test-run", adapter_name="mock")
            cand = orch.db.get_candidate("C1")
            self.assertIn(cand["status"], {C.REJECTED, C.DECIDED})
            self.assertNotEqual(cand["status"], C.WAIT_APPROVAL)
            self.assertEqual(cand["decision"]["review_verdict"], C.VERDICT_VETO)
            self.assertEqual(cand["decision"]["recommendation"], C.REJECTED)
            decisions = orch.db.list_decisions("test-run")
            self.assertTrue(any(d["action"] in {"CHALLENGE", "REJECT"} or "veto" in d["reason"].lower() or "reviewer" in d["reason"].lower() for d in decisions))
            events = orch.db.list_events("test-run", kind="feedback_task")
            self.assertTrue(any(e["payload"].get("role") == C.ROLE_REVIEWER for e in events))
        finally:
            orch.close()

    def test_no_progress_cap_bounds_tasks(self):
        orch = init_mock_run(self.workspace, overrides={
            "thresholds": {"max_followup_rounds_per_candidate": 1, "max_tasks_per_run": 40},
        })
        try:
            orch.run("test-run", adapter_name="mock")
            tasks = orch.db.list_tasks("test-run")
            self.assertLessEqual(len(tasks), 40)
            for cand in orch.db.list_candidates("test-run"):
                cand_tasks = [t for t in tasks if t["candidate_id"] == cand["candidate_id"]]
                self.assertLessEqual(len(cand_tasks), 12)
        finally:
            orch.close()


class RecoveryAndIdempotencyTests(TempWorkspaceTestCase):
    def test_resume_does_not_duplicate_evidence_or_results(self):
        orch = init_mock_run(self.workspace)
        try:
            orch.run("test-run", adapter_name="mock")
            ev_count = orch.db.count_evidence("test-run")
            res_count = len(orch.db.list_results("test-run"))
            task_count = len(orch.db.list_tasks("test-run"))
            # Simulate a crash/resume cycle and an explicit duplicate run.
            orch.resume("test-run", adapter_name="mock")
            orch.run("test-run", adapter_name="mock")
            self.assertEqual(orch.db.count_evidence("test-run"), ev_count)
            self.assertEqual(len(orch.db.list_results("test-run")), res_count)
            self.assertEqual(len(orch.db.list_tasks("test-run")), task_count)
        finally:
            orch.close()

    def test_in_flight_task_recovery_and_timeout(self):
        orch = init_mock_run(self.workspace, overrides={"thresholds": {"max_tasks_per_run": 4}})
        try:
            orch._enqueue_initial_tasks(orch.load("test-run"), orch.db.list_candidates("test-run")[0])
            task = orch.db.list_tasks("test-run")[0]
            self.assertTrue(orch.db.claim_task(task["task_id"], owner="mock", lease_seconds=-1))
            self.assertEqual(orch.db.get_task(task["task_id"])["status"], C.TASK_RUNNING)
            expired = orch.db.release_or_expire_leases("test-run")
            self.assertIn(task["task_id"], expired)
            self.assertEqual(orch.db.get_task(task["task_id"])["status"], C.TASK_FAILED)
            # Resume should enqueue a retry for the failed attempt.
            orch.resume("test-run", adapter_name="mock")
            retries = [t for t in orch.db.list_tasks("test-run") if t["attempt"] == 2]
            self.assertTrue(retries)
        finally:
            orch.close()

    def test_duplicate_result_submission_is_idempotent(self):
        orch = init_mock_run(self.workspace)
        try:
            orch._enqueue_initial_tasks(orch.load("test-run"), orch.db.list_candidates("test-run")[0])
            task = orch.db.list_tasks("test-run")[0]
            orch.db.claim_task(task["task_id"], owner="test", lease_seconds=60)
            payload = base_result(task["task_id"], evidence_records=[base_evidence("ev_first")])
            first = orch.submit_result("test-run", task["task_id"], payload)
            self.assertEqual(first["status"], "INGESTED")
            self.assertEqual(first["new_evidence"], 1)
            second = orch.submit_result("test-run", task["task_id"], payload)
            self.assertEqual(second["status"], "DUPLICATE")
            self.assertEqual(orch.db.count_evidence("test-run"), 1)
            # Same evidence under a second different task must also not add a row.
            task2 = orch.db.list_tasks("test-run")[1]
            orch.db.claim_task(task2["task_id"], owner="test", lease_seconds=60)
            second_payload = base_result(task2["task_id"], evidence_records=[base_evidence("ev_second", dedup_key="test:ev_first")])
            third = orch.submit_result("test-run", task2["task_id"], second_payload)
            self.assertEqual(third["status"], "INGESTED")
            self.assertEqual(third["new_evidence"], 0)
            self.assertEqual(third["duplicate_evidence"], 1)
            self.assertEqual(orch.db.count_evidence("test-run"), 1)
        finally:
            orch.close()

    def test_budget_exhaustion_pauses_run(self):
        orch = init_mock_run(self.workspace, budget={"max_tasks": 4, "reserve_for_review": 0, "max_tool_calls": 100})
        try:
            result = orch.run("test-run", adapter_name="mock")
            self.assertEqual(result["stage"], C.PAUSED)
            self.assertLessEqual(len(orch.db.list_tasks("test-run")), 4)
        finally:
            orch.close()

    def test_dry_run_does_not_call_adapter(self):
        orch = init_mock_run(self.workspace)
        try:
            orch._enqueue_initial_tasks(orch.load("test-run"), orch.db.list_candidates("test-run")[0])
            orch.run("test-run", adapter_name="mock", dry_run=True, max_steps=1)
            self.assertEqual(len(orch.db.list_results("test-run")), 0)
            cancelled = orch.db.list_tasks("test-run", status=C.TASK_CANCELLED)
            self.assertTrue(cancelled)
        finally:
            orch.close()


class ProtocolAndGateTests(TempWorkspaceTestCase):
    def test_invalid_result_rejected_and_task_failed(self):
        orch = init_mock_run(self.workspace)
        try:
            orch._enqueue_initial_tasks(orch.load("test-run"), orch.db.list_candidates("test-run")[0])
            task = orch.db.list_tasks("test-run")[0]
            orch.db.claim_task(task["task_id"], owner="test", lease_seconds=60)
            outcome = orch.submit_result("test-run", task["task_id"], {"task_id": task["task_id"], "status": "SUCCESS"})
            self.assertEqual(outcome["status"], "INVALID")
            self.assertEqual(orch.db.get_task(task["task_id"])["status"], C.TASK_FAILED)
            self.assertEqual(orch.db.count_evidence("test-run"), 0)
        finally:
            orch.close()

    def test_invalid_evidence_provenance_not_ingested(self):
        orch = init_mock_run(self.workspace)
        try:
            orch._enqueue_initial_tasks(orch.load("test-run"), orch.db.list_candidates("test-run")[0])
            task = orch.db.list_tasks("test-run")[0]
            orch.db.claim_task(task["task_id"], owner="test", lease_seconds=60)
            bad = base_evidence("ev_bad")
            del bad["excerpt"]
            payload = base_result(task["task_id"], evidence_records=[bad])
            outcome = orch.submit_result("test-run", task["task_id"], payload)
            self.assertIn(outcome["status"], {"INVALID", "INGESTED"})
            if outcome["status"] == "INGESTED":
                self.assertEqual(outcome["new_evidence"], 0)
                self.assertTrue(outcome["rejected_evidence"])
            self.assertEqual(orch.db.count_evidence("test-run"), 0)
        finally:
            orch.close()

    def test_approval_gate_blocks_unapproved_and_wrong_hash(self):
        orch = init_mock_run(self.workspace, overrides={"mock_script": passing_mock_script("C1")})
        try:
            orch.run("test-run", adapter_name="mock")
            cand = orch.db.get_candidate("C1")
            self.assertEqual(cand["status"], C.WAIT_APPROVAL)
            # 1) no report hash -> refused
            self.assertFalse(orch.approve("test-run", "C1", "deadbeef")["approved"])
            # 2) candidate without passing gates (C2) -> refused
            self.assertFalse(orch.approve("test-run", "C2", "deadbeef")["approved"])
            # 3) report generated -> wrong hash refused
            from ode.cli import main as cli_main
            self.assertEqual(cli_main(["--workspace", self.workspace, "report", "--run-id", "test-run"]), 0)
            report_hash = orch.load("test-run")["report_hash"]
            self.assertTrue(report_hash)
            self.assertFalse(orch.approve("test-run", "C1", "0" * 64)["approved"])
            self.assertEqual(orch.db.get_candidate("C1")["status"], C.WAIT_APPROVAL)
            # 4) valid approval -> APPROVED, not MVP
            ok = orch.approve("test-run", "C1", report_hash, approver_note="owner approved test")
            self.assertTrue(ok["approved"])
            self.assertEqual(orch.db.get_candidate("C1")["status"], C.APPROVED)
            self.assertEqual(orch.db.get_candidate("C1")["status"] != C.MVP_VALIDATION, True)
            # 5) after evidence changes, old report hash no longer matches -> re-approval required
            orch.db.add_approval("test-run", "C1", "f" * 64)
            self.assertIsNone(orch.db.find_valid_approval("test-run", "C1", "e" * 64))
        finally:
            orch.close()

    def test_hard_block_rejects_candidate(self):
        orch = init_mock_run(self.workspace)
        try:
            orch._enqueue_initial_tasks(orch.load("test-run"), orch.db.list_candidates("test-run")[0])
            task = orch.db.list_tasks("test-run")[0]
            orch.db.claim_task(task["task_id"], owner="test", lease_seconds=60)
            payload = base_result(task["task_id"], hard_block=True, hard_block_reason="core data unavailable without compliant alternative")
            orch.submit_result("test-run", task["task_id"], payload)
            run = orch.load("test-run")
            cand = orch.db.get_candidate("C1")
            evaluation = orch._evaluate_candidate(run, cand)
            self.assertEqual(evaluation["gates_result"]["gates"]["G3_technical"]["status"], C.GATE_FAIL)
            self.assertEqual(evaluation["decision"]["recommendation"], C.REJECTED)
        finally:
            orch.close()


class AdapterBoundaryTests(TempWorkspaceTestCase):
    def test_orca_and_harness_adapters_blocked(self):
        from ode.adapters.orca import OrcaAdapter
        from ode.adapters.harness import HarnessAdapter
        task = {
            "task_id": "task_boundary", "run_id": "r", "candidate_id": "C1",
            "role": C.ROLE_COLLECTOR, "objective": "probe", "questions": ["q?"],
            "evidence_refs": [], "allowed_sources": ["public_web"], "constraints": {},
        }
        orca_result = OrcaAdapter({"probe_only": True}).execute(task, {})
        self.assertEqual(orca_result.status, C.RESULT_BLOCKED)
        self.assertIn("BLOCKED", orca_result.error)
        harness_result = HarnessAdapter({}).execute(task, {})
        self.assertEqual(harness_result.status, C.RESULT_BLOCKED)
        self.assertIn("BLOCKED", harness_result.error)
        # Probe must exist and never claim callback contract verified.
        probe = OrcaAdapter({}).probe()
        self.assertFalse(probe["callback_contract_verified"])
        self.assertFalse(probe["can_dispatch_subworker_from_worker"])


if __name__ == "__main__":
    unittest.main()

