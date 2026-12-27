import unittest
from src.audit.causality_guard import verify_strict_causality
from src.risk.macro_shock_guard import evaluate_macro_context_shock

class TestWorldModelGuards(unittest.TestCase):
    def test_macro_context_shock_escalates_on_vix_and_index_crash(self):
        calm = evaluate_macro_context_shock(vix_level=15.0, index_logret_1=0.002, dxy_logret_1=-0.001)
        self.assertEqual(calm.capital_scale, 1.0)
        self.assertIsNone(calm.regime_override)

        panic = evaluate_macro_context_shock(vix_level=42.0, index_logret_1=-0.055, dxy_logret_1=0.015, tlt_logret_1=0.02)
        self.assertEqual(panic.capital_scale, 0.0)
        self.assertEqual(panic.regime_override, "S2")

    def test_strict_causality_blocks_future_feature_timestamps(self):
        ok = verify_strict_causality(1_700_000_000_000.0, [1_699_999_999_500.0, 1_700_000_000_000.0])
        self.assertTrue(ok.causal_valid)

        leak = verify_strict_causality(1_700_000_000_000.0, [1_699_999_999_500.0, 1_700_000_000_250.0])
        self.assertFalse(leak.causal_valid)
        self.assertIn("CAUSALITY_LOOKAHEAD_VIOLATION", leak.reason)

if __name__ == "__main__":
    unittest.main()
