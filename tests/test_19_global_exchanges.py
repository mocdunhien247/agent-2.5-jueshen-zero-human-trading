from datetime import datetime, timezone
import unittest
from src.api.global_pretrade_router import GlobalPreTradeRouter
from src.market_physics.global_exchange_registry import GLOBAL_EXCHANGES
from src.market_physics.global_session_clock import get_global_exchange_session

class Test19GlobalExchanges(unittest.TestCase):
    def test_all_19_exchanges_registered_and_routable(self):
        self.assertGreaterEqual(len(GLOBAL_EXCHANGES), 19)
        router = GlobalPreTradeRouter()
        cases = [
            ("VN_DERIVATIVES", "VN30F1M", 2, 1485.0, 1480.0, 3.0),
            ("VN_MXV_COMMODITIES", "ZCE", 1, 12_500_000.0, 12_400_000.0, 2.0),
            ("IN_NSE", "RELIANCE", 10, 1300.0, 1290.0, 1.0),
            ("AU_ASX", "BHP", 20, 42.0, 41.5, 1.0),
            ("CA_TSX", "RY", 15, 165.0, 164.0, 1.0),
            ("TW_TWSE", "2330", 1000, 1050.0, 1040.0, 1.0),
        ]
        for idx, (ex, sym, qty, px, ref, lev) in enumerate(cases, start=1):
            res = router.evaluate_order(ex, sym, qty, px, ref, leverage=lev, now_sec=float(idx), total_nav_usd=500_000.0)
            self.assertTrue(res.approved, f"Failed for {ex}: {res.reason}")

    def test_new_venues_session_clock_and_twse_10pct_band(self):
        # Mon 2026-12-28 04:30 UTC -> 10:00 IST (IN_NSE open), 15:30 AEDT (AU_ASX open), 12:30 TST (TWSE open), 23:30 EST (CA_TSX closed)
        mon_utc = datetime(2026, 12, 28, 4, 30, tzinfo=timezone.utc)
        self.assertTrue(get_global_exchange_session("IN_NSE", mon_utc).allow_new_orders)
        self.assertTrue(get_global_exchange_session("AU_ASX", mon_utc).allow_new_orders)
        self.assertTrue(get_global_exchange_session("TW_TWSE", mon_utc).allow_new_orders)
        self.assertFalse(get_global_exchange_session("CA_TSX", mon_utc).allow_new_orders)

        router = GlobalPreTradeRouter()
        tw_breach = router.evaluate_order("TW_TWSE", "2330", 1000, 1200.0, 1000.0, now_sec=1.0)
        self.assertFalse(tw_breach.approved)
        self.assertIn("DAILY_PRICE_BAND_BREACH", tw_breach.reason)

if __name__ == "__main__":
    unittest.main()
