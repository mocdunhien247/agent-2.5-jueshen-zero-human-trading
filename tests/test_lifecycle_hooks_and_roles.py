import unittest
from src.safety_gate.lifecycle_hooks_guard import evaluate_five_immutable_trading_rules
from src.ai_policy.role_separation_guard import verify_segregation_of_duties

class TestLifecycleHooksAndRoleSeparation(unittest.TestCase):
    def test_blocks_when_any_of_five_immutable_rules_missing(self):
        bad = evaluate_five_immutable_trading_rules(True, True, False, True, False)
        self.assertFalse(bad.approved)
        self.assertIn('RULE_3_OVERFITTING_AWARENESS', bad.failed_rules)
        self.assertIn('RULE_5_EXECUTION_REALISM', bad.failed_rules)
        ok = evaluate_five_immutable_trading_rules(True, True, True, True, True)
        self.assertTrue(ok.approved)
        self.assertEqual(ok.execution_mode, 'PAPER_ONLY')

    def test_enforces_strict_segregation_of_duties_across_agents(self):
        conflict = verify_segregation_of_duties('QUANT_STRATEGIST', 'QUANT_STRATEGIST', 'COMPLIANCE_BOT')
        self.assertFalse(conflict.approved)
        self.assertIn('SELF_APPROVAL_CONFLICT_BLOCK', conflict.reason)
        clean = verify_segregation_of_duties('QUANT_STRATEGIST', 'RISK_MANAGER', 'COMPLIANCE_MONITOR')
        self.assertTrue(clean.approved)

if __name__ == '__main__':
    unittest.main()
