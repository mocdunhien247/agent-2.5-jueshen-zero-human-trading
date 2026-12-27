import unittest
from src.market_physics.kline_tokenizer import tokenize_kline_hierarchical
from src.safety_gate.foundation_forecast_guard import verify_foundation_model_paths

class TestKronosFoundationGuards(unittest.TestCase):
    def test_hierarchical_kline_tokenizer_classifies_regimes(self):
        crash = tokenize_kline_hierarchical(0.0, 0.1, -4.5, -4.2, volume_z_score=3.4)
        self.assertEqual(crash.composite_token_id, "BEAR_CASCADE::EXTREME_VOL")
        self.assertTrue(crash.anomaly_flag)

        quiet = tokenize_kline_hierarchical(0.0, 0.12, -0.08, 0.05, volume_z_score=0.2)
        self.assertEqual(quiet.composite_token_id, "COMPRESSION::LOW_VOL")
        self.assertFalse(quiet.anomaly_flag)

    def test_foundation_forecast_guard_blocks_high_dispersion_tail_loss_and_beta(self):
        # High trajectory disagreement (std > 2.5%) -> blocked
        noisy = verify_foundation_model_paths("Kronos-base", [-4.0, -1.0, 1.5, 4.5, 6.0])
        self.assertFalse(noisy.approved)
        self.assertIn("HIGH_TRAJECTORY_DISPERSION_BLOCK", noisy.reason)

        # Unhedged market beta -> blocked
        unhedged = verify_foundation_model_paths("Kronos-small", [0.8, 1.0, 1.2], portfolio_beta_exposure=0.95)
        self.assertFalse(unhedged.approved)
        self.assertIn("UNHEDGED_MARKET_BETA_EXCEEDED", unhedged.reason)

        # Tight, positive consensus paths with hedged beta -> approved
        clean = verify_foundation_model_paths("Kronos-base", [0.9, 1.1, 1.2, 1.4], portfolio_beta_exposure=0.25)
        self.assertTrue(clean.approved)
        self.assertGreater(clean.position_scale, 0.5)

if __name__ == "__main__":
    unittest.main()
