"""Scoring and stage gate tests."""

import unittest

from ode.engine import constants as C
from ode.engine import gates as G
from ode.engine import scoring


def _evidence(eid, grade="D", claims=("problem",), group="xiaohongshu", source_type="xiaohongshu_note"):
    return {
        "evidence_id": eid, "source_type": source_type, "signal_grade": grade,
        "claim_ids": list(claims), "independence_group": group, "dedup_key": f"k:{eid}",
        "excerpt": "x", "content_hash": "a" * 64, "mock": False,
    }


class ScoringTests(unittest.TestCase):
    def test_unknown_dimensions_not_zeroed_and_range_reported(self):
        sc = scoring.compute_scorecard({"demand_strength": 4.0, "paid_evidence": None})
        self.assertGreater(sc["coverage"], 0)
        self.assertLess(sc["coverage"], 1)
        self.assertIsNotNone(sc["score"])
        self.assertLess(sc["min_possible_score"], sc["max_possible_score"])
        self.assertIsNone(sc["dimensions"]["paid_evidence"]["score"])
        self.assertNotEqual(sc["recommendation"], "GO")

    def test_all_known_high_score_go(self):
        dims = {d: 5 for d in C.DIMENSION_WEIGHTS}
        sc = scoring.compute_scorecard(dims, gates_passed=True)
        self.assertEqual(sc["score"], 100.0)
        self.assertEqual(sc["recommendation"], "GO")

    def test_score_bands(self):
        self.assertEqual(scoring.compute_scorecard({d: 3.5 for d in C.DIMENSION_WEIGHTS})["recommendation"], "VALIDATE")
        self.assertEqual(scoring.compute_scorecard({d: 2.0 for d in C.DIMENSION_WEIGHTS})["recommendation"], "NO_GO")

    def test_gate_failure_prevents_go(self):
        dims = {d: 5 for d in C.DIMENSION_WEIGHTS}
        sc = scoring.compute_scorecard(dims, gates_passed=False, gate_failures=["G3_technical"])
        self.assertEqual(sc["recommendation"], "NO_GO")

    def test_economics_formula(self):
        econ = scoring.compute_economics(price=100, variable_cost=40, fixed_cost=6000)
        self.assertEqual(econ["unit_contribution"], 60.0)
        self.assertEqual(econ["breakeven_customers"], 100.0)
        unknown = scoring.compute_economics()
        self.assertIsNone(unknown["unit_contribution"])
        self.assertIsNone(unknown["breakeven_customers"])
        negative = scoring.compute_economics(price=10, variable_cost=20, fixed_cost=1000)
        self.assertIsNone(negative["breakeven_customers"])


class GateTests(unittest.TestCase):
    def test_g1_requires_five_problems_and_two_source_groups(self):
        ev = [_evidence(f"p{i}") for i in range(5)]
        res = G.evaluate_gates(ev)
        self.assertEqual(res["gates"]["G1_demand"]["status"], C.GATE_FAIL)  # one source group only
        ev.append(_evidence("b1", group="bilibili", source_type="bilibili_comment"))
        res = G.evaluate_gates(ev)
        self.assertEqual(res["gates"]["G1_demand"]["status"], C.GATE_PASS)

    def test_g2_requires_two_ab_signals(self):
        ev = [_evidence("a1", grade="A", claims=("paid",)), _evidence("b1", grade="B", claims=("paid",), group="bilibili")]
        res = G.evaluate_gates(ev)
        self.assertIn(res["gates"]["G2_commercial"]["status"], {C.GATE_PASS, C.GATE_PASS_WITH_LIMITS})
        ev = [_evidence("a1", grade="A", claims=("paid",))]
        res = G.evaluate_gates(ev)
        self.assertEqual(res["gates"]["G2_commercial"]["status"], C.GATE_CONDITIONAL)
        ev = [_evidence("a1", grade="D", claims=("paid",))]
        self.assertEqual(G.evaluate_gates(ev)["gates"]["G2_commercial"]["status"], C.GATE_FAIL)

    def test_g3_hard_block_cannot_be_offset(self):
        res = G.evaluate_gates([_evidence("x")], hard_block=True, hard_block_reason="core data unavailable")
        self.assertEqual(res["gates"]["G3_technical"]["status"], C.GATE_FAIL)
        self.assertIn("G3_technical", res["hard_failures"])
        dims = {d: 5 for d in C.DIMENSION_WEIGHTS}
        sc = scoring.compute_scorecard(dims, gates_passed=False, gate_failures=res["hard_failures"])
        dec = G.aggregate_decision(gates_result=res, scorecard=sc)
        self.assertEqual(dec["recommendation"], C.REJECTED)

    def test_g5_veto_and_conditional(self):
        ev = [_evidence("x")]
        veto = G.evaluate_gates(ev, review_verdict=C.VERDICT_VETO)
        self.assertEqual(veto["gates"]["G5_review"]["status"], C.GATE_FAIL)
        cond = G.evaluate_gates(ev, review_verdict=C.VERDICT_CONDITIONAL)
        self.assertEqual(cond["gates"]["G5_review"]["status"], C.GATE_CONDITIONAL)
        pending = G.evaluate_gates(ev)
        self.assertEqual(pending["gates"]["G5_review"]["status"], C.GATE_PENDING)

    def test_g6_requires_human_approval(self):
        res = G.evaluate_gates([])
        self.assertEqual(res["gates"]["G6_human"]["status"], C.GATE_PENDING)
        res = G.evaluate_gates([], approval={"present": True, "valid": False})
        self.assertEqual(res["gates"]["G6_human"]["status"], C.GATE_FAIL)
        res = G.evaluate_gates([], approval={"present": True, "valid": True, "approval_id": "a"})
        self.assertEqual(res["gates"]["G6_human"]["status"], C.GATE_PASS)


if __name__ == "__main__":
    unittest.main()

