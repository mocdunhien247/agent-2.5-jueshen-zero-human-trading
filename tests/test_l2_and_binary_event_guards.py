import unittest
from src.market_physics.l2_book_skew_guard import evaluate_l2_orderbook_skew
from src.safety_gate.binary_event_jump_guard import evaluate_binary_event_jump_risk

class TestL2AndBinaryEventGuards(unittest.TestCase):
    def test_l2_liquidity_vacuum_and_spoofing_skew_blocked(self):
        vac = evaluate_l2_orderbook_skew([10.0, 15.0], [10.0, 15.0], prev_total_l2_depth=200.0)
        self.assertFalse(vac.approved)
        self.assertIn("L2_LIQUIDITY_WITHDRAW_VACUUM", vac.reason)

        skew = evaluate_l2_orderbook_skew([190.0, 150.0], [5.0, 5.0], prev_total_l2_depth=350.0)
        self.assertFalse(skew.approved)
        self.assertIn("L2_EXTREME_SKEW_SPOOFING_BLOCK", skew.reason)

    def test_binary_event_expiry_and_ws_lag_blocked(self):
        exp = evaluate_binary_event_jump_risk(time_to_resolution_sec=30.0, proposed_leverage=2.0)
        self.assertFalse(exp.approved)
        self.assertIn("BINARY_EVENT_EXPIRY_JUMP_BLOCK", exp.reason)

        ok = evaluate_binary_event_jump_risk(time_to_resolution_sec=180.0, proposed_leverage=1.5, ws_lag_ms=20.0)
        self.assertTrue(ok.approved)

if __name__ == "__main__":
    unittest.main()
