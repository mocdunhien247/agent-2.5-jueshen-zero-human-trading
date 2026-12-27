import unittest
from src.market_physics.dataops_feature_quality_guard import verify_dataops_feature_readiness

class TestDataOpsFeatureQualityGuard(unittest.TestCase):
    def test_blocks_incomplete_warmup_and_bar_gaps(self):
        cold = verify_dataops_feature_readiness(30, 60, 0, {'rsi_30': 55.0})
        self.assertFalse(cold.healthy)
        self.assertIn('INSUFFICIENT_INDICATOR_WARMUP', cold.reason)
        gapped = verify_dataops_feature_readiness(100, 60, 2, {'rsi_30': 55.0})
        self.assertFalse(gapped.healthy)
        ok = verify_dataops_feature_readiness(100, 60, 0, {'rsi_30': 55.0, 'macd': 1.2})
        self.assertTrue(ok.healthy)

if __name__ == '__main__':
    unittest.main()
