import unittest
from src.audit.xai_attributor import compute_risk_feature_attribution
from src.market_physics.lob_integrity import evaluate_lob_toxicity
from src.risk.basis_cointegration import BasisCointegrationMonitor
from src.risk.kalman_microprice import KalmanMicroPriceFilter

class TestMl4tAlphaShieldV103(unittest.TestCase):
    def test_lob_vpin_and_spoofing_churn(self):
        clean = evaluate_lob_toxicity(500.0, 480.0, 200.0, 400.0)
        self.assertFalse(clean.toxic_flow_detected)
        toxic = evaluate_lob_toxicity(950.0, 50.0, 100.0, 100.0)
        self.assertTrue(toxic.toxic_flow_detected)
        self.assertIn("HIGH_VPIN", toxic.reason)

    def test_kalman_filter_denoises_bid_ask_bounce(self):
        kf = KalmanMicroPriceFilter(process_variance=1e-4, measurement_variance=1e-2)
        noisy_prices = [100.0, 101.0, 99.0, 101.0, 99.0, 100.5]
        filtered = [kf.update(p) for p in noisy_prices]
        self.assertLess(abs(filtered[-1] - 100.0), 0.6)

    def test_basis_cointegration_detects_structural_break(self):
        mon = BasisCointegrationMonitor(alpha=0.1, z_threshold=3.0, min_samples=5)
        for i in range(15):
            st = mon.update(148_500.0, 1485.0 + (i % 2) * 0.2)
            self.assertFalse(st.structural_break)
        brk = mon.update(148_500.0, 1430.0)
        self.assertTrue(brk.structural_break)
        self.assertIn("BASIS_COINTEGRATION_BREAK", brk.reason)

    def test_xai_risk_attribution_sums_to_100(self):
        attr = compute_risk_feature_attribution(0.56, 0.13, 0.30, 0.02, posterior_uq=0.14)
        self.assertAlmostEqual(sum(attr.values()), 100.0, places=1)
        self.assertGreater(attr["ood_regime_shift"], attr["microstructure_spoofing"])

if __name__ == "__main__":
    unittest.main()
