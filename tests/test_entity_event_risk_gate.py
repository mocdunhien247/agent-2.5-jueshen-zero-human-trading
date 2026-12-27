import unittest
from src.safety_gate.entity_event_risk_gate import evaluate_entity_level_event_risk

class TestEntityEventRiskGate(unittest.TestCase):
    def test_blocks_wrong_entity_attribution_and_existential_risks(self):
        # News attributed to AAPL cannot be blindly applied to supplier NVDA
        mismatch = evaluate_entity_level_event_risk("NVDA", "AAPL", 0.90, "ROUTINE_OPERATION", 0.95)
        self.assertFalse(mismatch.approved_for_entry)
        self.assertFalse(mismatch.entity_matched)
        self.assertIn("ENTITY_SYMBOL_MISMATCH_BLOCK", mismatch.reason)

        # Insolvency or delisting notice on target symbol immediately blocks entry
        insolvency = evaluate_entity_level_event_risk("XYZ", "XYZ", -0.20, "DEFAULT_INSOLVENCY", 0.85)
        self.assertFalse(insolvency.approved_for_entry)
        self.assertEqual(insolvency.position_scale, 0.0)
        self.assertIn("EXISTENTIAL_CORPORATE_RISK_BLOCK", insolvency.reason)

    def test_throttles_earnings_miss_and_approves_clean_entity_event(self):
        miss = evaluate_entity_level_event_risk("FPT", "FPT", -0.55, "EARNINGS_MISS", 0.90)
        self.assertTrue(miss.approved_for_entry)
        self.assertEqual(miss.position_scale, 0.40)

        clean = evaluate_entity_level_event_risk("FPT", "FPT", 0.65, "ROUTINE_OPERATION", 0.90)
        self.assertTrue(clean.approved_for_entry)
        self.assertEqual(clean.position_scale, 1.0)

if __name__ == "__main__":
    unittest.main()
