import unittest
from src.risk.pairs_cointegration_guard import verify_chronological_label_boundary, evaluate_pairs_cointegration_safety

class TestPairsCointegrationGuard(unittest.TestCase):
    def test_chronological_spread_label_boundary_prevents_leakage(self):
        self.assertFalse(verify_chronological_label_boundary(95, forecast_horizon_bars=10, test_start_idx=100))
        self.assertTrue(verify_chronological_label_boundary(85, forecast_horizon_bars=10, test_start_idx=100, embargo_bars=2))

    def test_blocks_broken_cointegration_and_extreme_spread_divergence(self):
        broken = evaluate_pairs_cointegration_safety(1.8, cointegration_pvalue=0.18, rolling_correlation=0.80)
        self.assertFalse(broken.approved)
        self.assertIn('COINTEGRATION_BROKEN', broken.reason)
        div = evaluate_pairs_cointegration_safety(4.1, cointegration_pvalue=0.01, rolling_correlation=0.85)
        self.assertFalse(div.approved)
        self.assertIn('SPREAD_DIVERGENCE_STOP_LOSS', div.reason)
        ok = evaluate_pairs_cointegration_safety(1.9, cointegration_pvalue=0.02, rolling_correlation=0.85)
        self.assertTrue(ok.approved)

if __name__ == '__main__':
    unittest.main()
