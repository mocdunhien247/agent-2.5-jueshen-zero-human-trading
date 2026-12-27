from datetime import datetime, timezone
import unittest
from src.api.global_pretrade_router import GlobalPreTradeRouter
from src.market_physics.global_exchange_registry import GLOBAL_EXCHANGES
from src.market_physics.global_session_clock import get_global_exchange_session

class Test13GlobalExchanges(unittest.TestCase):
    def test_all_13_exchanges_registered_and_routable(self):
        self.assertGreaterEqual(len(GLOBAL_EXCHANGES), 13)
        router = GlobalPreTradeRouter()
        cases = [
            ("VN_HNX", "SHS", 100, 15_000.0, 14_500.0, 1.0),
            ("VN_UPCOM", "ACV", 100, 110_000.0, 100_000.0, 1.0),
            ("UK_LSE", "HSBA", 50, 720.0, 715.0, 1.0),
            ("KR_KRX", "005930", 10, 65_000.0, 60_000.0, 1.0),
            ("SG_SGX", "D05", 100, 42.5, 42.0, 1.0),
            ("GLOBAL_FX_SPOT", "EURUSD", 10_000, 1.085, 1.084, 1.5),
        ]
        for idx, (ex, sym, qty, px, ref, lev) in enumerate(cases, start=1):
            res = router.evaluate_order(ex, sym, qty, px, ref, leverage=lev, now_sec=float(idx), total_nav_usd=500_000.0)
            self.assertTrue(res.approved, f"Failed for {ex}: {res.reason}")

    def test_session_clock_and_price_bands_on_new_venues(self):
        # Mon 2026-12-28 03:00 UTC -> 10:00 ICT (VN open), 12:00 KST (KRX open), 12:00 SGT (SGX midday break)
        mon_utc = datetime(2026, 12, 28, 4, 15, tzinfo=timezone.utc)
        self.assertTrue(get_global_exchange_session("VN_HNX", mon_utc).allow_new_orders)
        self.assertTrue(get_global_exchange_session("KR_KRX", mon_utc).allow_new_orders)
        self.assertFalse(get_global_exchange_session("SG_SGX", mon_utc).allow_new_orders)

        router = GlobalPreTradeRouter()
        hnx_breach = router.evaluate_order("VN_HNX", "PVS", 100, 45_000.0, 40_000.0, now_sec=1.0)
        self.assertFalse(hnx_breach.approved)
        self.assertIn("DAILY_PRICE_BAND_BREACH", hnx_breach.reason)

if __name__ == "__main__":
    unittest.main()
