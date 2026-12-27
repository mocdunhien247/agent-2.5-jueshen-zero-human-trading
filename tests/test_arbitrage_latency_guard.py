import unittest
from src.safety_gate.arbitrage_latency_guard import verify_cross_exchange_arbitrage

class TestArbitrageLatencyGuard(unittest.TestCase):
    def test_missing_signal_or_clock_skew_fails_closed(self):
        missing = verify_cross_exchange_arbitrage(10.0, 1.0, None)
        self.assertFalse(missing.approved)
        self.assertIn("MISSING_OR_CORRUPT", missing.reason)

        skewed = verify_cross_exchange_arbitrage(15.0, 1.0, 1.0, clock_skew_ms=25.0)
        self.assertFalse(skewed.approved)
        self.assertIn("CLOCK_SKEW_BREACH", skewed.reason)

    def test_stale_feed_and_partial_fill_risk_blocked(self):
        stale = verify_cross_exchange_arbitrage(15.0, 1.0, 1.0, feed_age_b_ms=400.0)
        self.assertFalse(stale.approved)
        self.assertIn("STALE_ARB_FEED", stale.reason)

        low_liq = verify_cross_exchange_arbitrage(15.0, 1.0, 1.0, leg_fill_prob_a=0.90, leg_fill_prob_b=0.80)
        self.assertFalse(low_liq.approved)
        self.assertIn("LOW_JOINT_FILL_PROB", low_liq.reason)

if __name__ == "__main__":
    unittest.main()
