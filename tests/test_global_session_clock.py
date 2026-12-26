import unittest
from datetime import datetime, timezone
from src.market_physics.global_session_clock import get_global_exchange_session

class TestGlobalSessionClock(unittest.TestCase):
    def test_us_equities_regular_open_and_weekend_closed(self):
        wed_open = datetime(2026, 12, 23, 15, 0, tzinfo=timezone.utc)
        s_open = get_global_exchange_session("US_EQUITIES", wed_open)
        self.assertTrue(s_open.allow_new_orders)
        self.assertEqual(s_open.phase, "CONTINUOUS_OPEN")

        sat_closed = datetime(2026, 12, 26, 15, 0, tzinfo=timezone.utc)
        s_closed = get_global_exchange_session("US_EQUITIES", sat_closed)
        self.assertFalse(s_closed.allow_new_orders)
        self.assertEqual(s_closed.phase, "CLOSED")

    def test_tokyo_tse_midday_recess_and_crypto_247(self):
        jst_lunch = datetime(2026, 12, 23, 3, 0, tzinfo=timezone.utc)
        tse = get_global_exchange_session("JP_TSE", jst_lunch)
        self.assertFalse(tse.allow_new_orders)
        self.assertEqual(tse.phase, "MIDDAY_BREAK")

        sat = datetime(2026, 12, 26, 15, 0, tzinfo=timezone.utc)
        crypto = get_global_exchange_session("GLOBAL_CRYPTO_247", sat)
        self.assertTrue(crypto.allow_new_orders)

if __name__ == "__main__":
    unittest.main()
