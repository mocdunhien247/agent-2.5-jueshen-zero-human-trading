import unittest
from src.safety_gate.order_throttle_guard import ExchangeOrderThrottleGuard

class TestOrderThrottleGuard(unittest.TestCase):
    def test_blocks_high_frequency_order_spam_within_one_second(self):
        guard = ExchangeOrderThrottleGuard(max_orders_per_sec=2, max_orders_per_min=10)
        self.assertTrue(guard.check_and_record(100.1).allowed)
        self.assertTrue(guard.check_and_record(100.4).allowed)
        blocked = guard.check_and_record(100.8)
        self.assertFalse(blocked.allowed)
        self.assertIn("SSC_HFT_SPAM_BLOCKED_1S", blocked.reason)

    def test_allows_orders_after_sliding_window_expires(self):
        guard = ExchangeOrderThrottleGuard(max_orders_per_sec=1, max_orders_per_min=2)
        self.assertTrue(guard.check_and_record(10.0).allowed)
        self.assertFalse(guard.check_and_record(10.5).allowed)
        self.assertTrue(guard.check_and_record(11.5).allowed)

if __name__ == "__main__":
    unittest.main()
