"""State machine transition tests."""

import unittest

from ode.engine import constants as C
from ode.engine import state_machine as SM


class StateMachineTests(unittest.TestCase):
    def test_happy_path_run_transitions(self):
        path = [C.INIT, C.DISCOVER, C.CLUSTER, C.VALIDATE, C.REVIEW, C.DECIDE, C.WAIT_APPROVAL, C.MVP_VALIDATION, C.CLOSED]
        for a, b in zip(path, path[1:]):
            self.assertTrue(SM.can_transition_run(a, b), f"{a}->{b} should be legal")
            SM.assert_run_transition(a, b)

    def test_run_terminal_states_have_no_outgoing(self):
        for terminal in (C.CLOSED, C.REJECTED):
            for target in C.RUN_STAGES:
                self.assertFalse(SM.can_transition_run(terminal, target))

    def test_run_can_pause_and_resume(self):
        for stage in C.ACTIVE_RUN_STAGES:
            self.assertTrue(SM.can_transition_run(stage, C.PAUSED))
            self.assertTrue(SM.can_transition_run(stage, C.BLOCKED))
        for target in C.ACTIVE_RUN_STAGES:
            self.assertTrue(SM.can_transition_run(C.PAUSED, target))
            self.assertTrue(SM.can_transition_run(C.BLOCKED, target))

    def test_run_rollback_and_illegal_skip(self):
        self.assertTrue(SM.can_transition_run(C.REVIEW, C.VALIDATE))
        self.assertTrue(SM.can_transition_run(C.DECIDE, C.VALIDATE))
        with self.assertRaises(SM.TransitionError):
            SM.assert_run_transition(C.INIT, C.CLOSED)
        with self.assertRaises(SM.TransitionError):
            SM.assert_run_transition(C.DECIDE, C.CLOSED)

    def test_candidate_happy_path(self):
        path = [C.DISCOVERED, C.VALIDATING, C.REVIEW_PENDING, C.DECIDED, C.WAIT_APPROVAL, C.APPROVED, C.MVP_VALIDATION, C.CLOSED]
        for a, b in zip(path, path[1:]):
            self.assertTrue(SM.can_transition_candidate(a, b), f"{a}->{b}")

    def test_candidate_can_reject_directly_from_decided(self):
        self.assertTrue(SM.can_transition_candidate(C.DECIDED, C.REJECTED))
        self.assertTrue(SM.can_transition_candidate(C.VALIDATING, C.REJECTED))
        self.assertTrue(SM.can_transition_candidate(C.WAIT_APPROVAL, C.REJECTED))

    def test_candidate_cannot_skip_approval_to_mvp(self):
        self.assertFalse(SM.can_transition_candidate(C.DECIDED, C.MVP_VALIDATION))
        self.assertFalse(SM.can_transition_candidate(C.DISCOVERED, C.APPROVED))

    def test_enters_mvp_requires_valid_approval(self):
        with self.assertRaises(SM.TransitionError):
            SM.assert_enters_mvp(C.WAIT_APPROVAL, False)
        with self.assertRaises(SM.ApprovalRequired):
            SM.assert_enters_mvp(C.WAIT_APPROVAL, False)
        with self.assertRaises(SM.TransitionError):
            SM.assert_enters_mvp(C.DECIDED, True)
        SM.assert_enters_mvp(C.WAIT_APPROVAL, True)

    def test_path_helpers(self):
        self.assertEqual(SM.path_to_run(C.INIT, C.CLUSTER), [C.DISCOVER, C.CLUSTER])
        self.assertEqual(SM.path_to_candidate(C.DECIDED, C.REJECTED), [C.REJECTED])


if __name__ == "__main__":
    unittest.main()

