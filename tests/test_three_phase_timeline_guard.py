import unittest
from src.audit.three_phase_timeline_guard import verify_training_testing_trading_timeline

class TestThreePhaseTimelineGuard(unittest.TestCase):
    def test_enforces_strict_training_testing_trading_separation(self):
        leak = verify_training_testing_trading_timeline(100.0, 120.0, 200.0, 190.0)
        self.assertFalse(leak.valid)
        self.assertIn('THREE_PHASE_LEAKAGE', leak.reason)
        ok = verify_training_testing_trading_timeline(100.0, 110.0, 150.0, 160.0)
        self.assertTrue(ok.valid)

if __name__ == '__main__':
    unittest.main()
