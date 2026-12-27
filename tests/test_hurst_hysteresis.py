import unittest
from src.market_physics.hurst_regime import RollingHurstEstimator

class TestHurstHysteresis(unittest.TestCase):
    def test_hysteresis_prevents_flip_flop_around_thresholds(self):
        est = RollingHurstEstimator(window=24)
        # Enter TRENDING_CASCADE (> 0.65)
        self.assertEqual(est._apply_hysteresis(0.68), "TRENDING_CASCADE")
        # Dip slightly to 0.62 (above exit threshold 0.60) -> stays TRENDING_CASCADE
        self.assertEqual(est._apply_hysteresis(0.62), "TRENDING_CASCADE")
        # Drop below 0.60 -> exits to NEUTRAL_NOISE
        self.assertEqual(est._apply_hysteresis(0.58), "NEUTRAL_NOISE")

        # Enter MEAN_REVERTING (< 0.45)
        self.assertEqual(est._apply_hysteresis(0.42), "MEAN_REVERTING")
        # Bounce slightly to 0.48 (below exit threshold 0.50) -> stays MEAN_REVERTING
        self.assertEqual(est._apply_hysteresis(0.48), "MEAN_REVERTING")
        # Rise above 0.50 -> exits to NEUTRAL_NOISE
        self.assertEqual(est._apply_hysteresis(0.52), "NEUTRAL_NOISE")

if __name__ == "__main__":
    unittest.main()
