"""Protocol schema validation tests (task/result/evidence/candidate/decision)."""

import unittest

from ode.engine import constants as C
from ode.engine import schemas
from ode.tests.helpers import base_evidence, base_result


class SchemaTests(unittest.TestCase):
    def test_valid_result_passes(self):
        self.assertEqual(schemas.validate_with_schema("result", base_result("task_1234")), [])

    def test_result_missing_required_field_fails(self):
        payload = base_result("task_1234")
        del payload["proposed_next_tasks"]
        errors = schemas.validate_with_schema("result", payload)
        self.assertTrue(any("proposed_next_tasks" in e for e in errors))

    def test_result_bad_enum_and_finding_kind(self):
        payload = base_result("task_1234", status="MAYBE")
        payload["findings"] = [{"kind": "OPINION", "claim": "x"}]
        errors = schemas.validate_with_schema("result", payload)
        self.assertTrue(any("status" in e for e in errors))
        self.assertTrue(any("kind" in e for e in errors))

    def test_result_unexpected_field_rejected(self):
        payload = base_result("task_1234", unexpected=True)
        self.assertTrue(schemas.validate_with_schema("result", payload))

    def test_evidence_requires_provenance(self):
        for missing in ["captured_at", "content_hash", "excerpt", "collection_method", "access_scope", "independence_group"]:
            record = base_evidence("ev_12345678")
            del record[missing]
            errors = schemas.validate_with_schema("evidence", record)
            self.assertTrue(any(missing in e for e in errors), f"missing {missing} should fail: {errors}")

    def test_evidence_valid_passes(self):
        self.assertEqual(schemas.validate_with_schema("evidence", base_evidence("ev_12345678")), [])

    def test_valid_task_passes_and_invalid_role_fails(self):
        task = {
            "task_id": "task_abcdef",
            "run_id": "r1",
            "candidate_id": "C1",
            "role": C.ROLE_MARKET,
            "objective": "test objective",
            "questions": ["q?"],
            "evidence_refs": [],
            "allowed_sources": ["imported_raw_data"],
            "constraints": {"read_only": True},
            "expected_output_schema": "result.schema.json",
            "parent_task_id": None,
            "attempt": 1,
            "deadline": "2026-12-23T23:59:59+00:00",
            "idempotency_key": "idem-12345678",
        }
        self.assertEqual(schemas.validate_with_schema("task", task), [])
        task["role"] = "hacker"
        self.assertTrue(schemas.validate_with_schema("task", task))

    def test_candidate_and_decision_schemas(self):
        candidate = {
            "candidate_id": "C1", "run_id": "r1", "title": "test candidate", "problem_summary": "test problem",
            "status": C.DISCOVERED, "cluster_key": "K1", "keywords": ["a"],
            "created_at": "2026-12-23T00:00:00+00:00", "updated_at": "2026-12-23T00:00:00+00:00",
        }
        self.assertEqual(schemas.validate_with_schema("candidate", candidate), [])
        candidate["status"] = "INVALID"
        self.assertTrue(schemas.validate_with_schema("candidate", candidate))
        decision = {
            "decision_id": "dec_1234", "run_id": "r1", "candidate_id": "C1",
            "stage_from": "VALIDATE", "stage_to": "DECIDE", "action": "DISPATCH",
            "reason": "testing", "created_at": "2026-12-23T00:00:00+00:00",
        }
        self.assertEqual(schemas.validate_with_schema("decision", decision), [])
        decision["action"] = "LAUNCH_ROCKET"
        self.assertTrue(schemas.validate_with_schema("decision", decision))


if __name__ == "__main__":
    unittest.main()

