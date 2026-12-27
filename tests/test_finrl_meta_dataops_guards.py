import unittest
from src.audit.three_phase_timeline_guard import verify_training_testing_trading_timeline
from src.market_physics.dataops_feature_quality_guard import verify_dataops_feature_readiness

class TestFinRlMetaDataOpsGuards(unittest.TestCase):
    def test_enforces_strict_training_testing_trading_separation(self):
        leak = verify_training_testing_trading_timeline(100.0, 120.0, 200.0, 190.0)
        self.assertFalse(leak.valid)
        self.assertIn('THREE_PHASE_LEAKAGE', leak.reason)
        ok = verify_training_testing_trading_timeline(100.0, 110.0, 150.0, 160.0)
        self.assertTrue(ok.valid)

    def test_blocks_incomplete_warmup_and_bar_gaps(self):
        cold = verify_dataops_feature_readiness(30, 60, 0, {'rsi_30': 55.0})
        self.assertFalse(cold.healthy)
        gapped = verify_dataops_feature_readiness(100, 60, 2, {'rsi_30': 55.0})
        self.assertFalse(gapped.healthy)
        ok = verify_dataops_feature_readiness(100, 60, 0, {'rsi_30': 55.0, 'macd': 1.2})
        self.assertTrue(ok.healthy)

if __name__ == '__main__':
    unittest.main()
