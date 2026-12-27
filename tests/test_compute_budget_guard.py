import unittest
from src.safety_gate.compute_budget_guard import evaluate_local_compute_budget

class TestComputeBudgetGuard(unittest.TestCase):
    def test_boundary_91_9_vs_92_0_vs_100_0(self):
        # 91.9% -> full primary local engine allowed for critical risk gating
        ok_919 = evaluate_local_compute_budget('RISK_GATE_AUDIT', 91.9, 50.0)
        self.assertTrue(ok_919.allowed)
        self.assertEqual(ok_919.execution_tier, 'PRIMARY_LOCAL_ENGINE')

        # 92.0% -> soft degrade for summary tasks, hard block for critical risk computation
        soft_920 = evaluate_local_compute_budget('SUMMARIZE_BRIEF', 92.0, 50.0)
        self.assertTrue(soft_920.allowed)
        self.assertEqual(soft_920.execution_tier, 'FAST_LOCAL_FALLBACK')

        crit_920 = evaluate_local_compute_budget('RISK_GATE_AUDIT', 92.0, 50.0)
        self.assertFalse(crit_920.allowed)
        self.assertIn('CRITICAL_TASK_BLOCKED', crit_920.reason)

        # 100.0% -> unconditional hard block even for soft tasks
        stop_100 = evaluate_local_compute_budget('SUMMARIZE_BRIEF', 100.0, 50.0)
        self.assertFalse(stop_100.allowed)
        self.assertIn('COMPUTE_QUOTA_EXHAUSTED_BLOCK', stop_100.reason)

if __name__ == '__main__':
    unittest.main()
