from datetime import datetime, timezone
import unittest
from src.api.global_pretrade_router import GlobalPreTradeRouter
from src.market_physics.global_exchange_registry import validate_global_exchange_order
from src.market_physics.global_session_clock import get_global_exchange_session
from src.risk.global_fx_portfolio_guard import evaluate_global_fx_portfolio_exposure

class TestGlobalCoverageComplete(unittest.TestCase):
    def test_session_clock_all_13_exchanges_open_break_and_closed(self):
        # Saturday weekend closure
        sat = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)
        for ex in ("VN_HOSE", "US_EQUITIES", "UK_LSE", "EU_XETRA_EURONEXT", "JP_TSE", "KR_KRX", "HK_HKEX", "SG_SGX", "US_CME_FUTURES", "GLOBAL_FX_SPOT"):
            self.assertFalse(get_global_exchange_session(ex, sat).allow_new_orders)
        self.assertTrue(get_global_exchange_session("GLOBAL_CRYPTO_247", sat).allow_new_orders)

        # Weekday specific windows
        # Mon 02:05 UTC -> 09:05 ICT (VN_HOSE ATO locked), 11:05 JST (JP_TSE open), 10:05 HKT (HKEX open)
        t1 = datetime(2026, 12, 28, 2, 5, tzinfo=timezone.utc)
        self.assertEqual(get_global_exchange_session("VN_HOSE", t1).phase, "AUCTION_LOCKED")
        self.assertTrue(get_global_exchange_session("JP_TSE", t1).allow_new_orders)
        self.assertTrue(get_global_exchange_session("HK_HKEX", t1).allow_new_orders)

        # Mon 05:00 UTC -> 12:00 ICT (VN lunch), 14:00 JST (JP open), 13:00 SGT (SGX open), 00:00 EST (US closed)
        t2 = datetime(2026, 12, 28, 5, 0, tzinfo=timezone.utc)
        self.assertEqual(get_global_exchange_session("VN_HNX", t2).phase, "MIDDAY_BREAK")
        self.assertTrue(get_global_exchange_session("SG_SGX", t2).allow_new_orders)
        self.assertFalse(get_global_exchange_session("US_EQUITIES", t2).allow_new_orders)

        # Mon 07:35 UTC -> 14:35 ICT (VN ATC), 16:35 JST (JP closed), 15:35 HKT (HK open), 08:35 CET (EU closed)
        t3 = datetime(2026, 12, 28, 7, 35, tzinfo=timezone.utc)
        self.assertEqual(get_global_exchange_session("VN_UPCOM", t3).phase, "AUCTION_LOCKED")
        self.assertFalse(get_global_exchange_session("JP_TSE", t3).allow_new_orders)
        self.assertTrue(get_global_exchange_session("HK_HKEX", t3).allow_new_orders)
        self.assertFalse(get_global_exchange_session("EU_XETRA_EURONEXT", t3).allow_new_orders)

        # Mon 10:00 UTC -> 10:00 GMT (UK_LSE open), 11:00 CET (EU open), 18:00 HKT (HK closed), 19:00 KST (KR closed)
        t4 = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
        self.assertTrue(get_global_exchange_session("UK_LSE", t4).allow_new_orders)
        self.assertTrue(get_global_exchange_session("EU_XETRA_EURONEXT", t4).allow_new_orders)
        self.assertFalse(get_global_exchange_session("HK_HKEX", t4).allow_new_orders)
        self.assertFalse(get_global_exchange_session("KR_KRX", t4).allow_new_orders)

        # Mon 15:00 UTC -> 10:00 EST (US open & FX open), 15:00 GMT (UK open), 23:00 SGT (SGX closed)
        t5 = datetime(2026, 12, 28, 15, 0, tzinfo=timezone.utc)
        self.assertTrue(get_global_exchange_session("US_EQUITIES", t5).allow_new_orders)
        self.assertTrue(get_global_exchange_session("GLOBAL_FX_SPOT", t5).allow_new_orders)
        self.assertFalse(get_global_exchange_session("SG_SGX", t5).allow_new_orders)

        # Mon 21:30 UTC -> 16:30 CST (CME maintenance break), 21:30 GMT (UK closed), 04:30 ICT Tue (VN closed)
        t6 = datetime(2026, 12, 28, 22, 30, tzinfo=timezone.utc)
        self.assertEqual(get_global_exchange_session("US_CME_FUTURES", t6).phase, "MIDDAY_BREAK")
        self.assertFalse(get_global_exchange_session("UK_LSE", t6).allow_new_orders)
        self.assertFalse(get_global_exchange_session("VN_HOSE", t6).allow_new_orders)

        # Mon 22:00 UTC -> 17:00 EST (FX daily rollover break) & unknown exchange
        t7 = datetime(2026, 12, 28, 22, 0, tzinfo=timezone.utc)
        self.assertEqual(get_global_exchange_session("GLOBAL_FX_SPOT", t7).phase, "MIDDAY_BREAK")
        self.assertFalse(get_global_exchange_session("UNKNOWN_EX", t7).allow_new_orders)

    def test_registry_fx_guard_and_router_edge_branches(self):
        self.assertFalse(validate_global_exchange_order("UNKNOWN", 10, 100, 100).approved)
        self.assertFalse(validate_global_exchange_order("US_EQUITIES", -5, 100, 100).approved)
        self.assertFalse(validate_global_exchange_order("VN_HOSE", 100, 100, 100, orders_per_sec=99).approved)
        self.assertFalse(validate_global_exchange_order("JP_TSE", 50, 1000, 1000).approved)

        fx_breach = evaluate_global_fx_portfolio_exposure("US_EQUITIES", 90_000.0, 10_000.0, 100_000.0)
        self.assertFalse(fx_breach.approved)
        self.assertIn("GLOBAL_NAV_CAP_EXCEEDED", fx_breach.reason)

        router = GlobalPreTradeRouter()
        self.assertFalse(router.evaluate_order("NO_SUCH_EX", "AAA", 10, 10.0, 10.0).approved)
        router.halt_venue("UK_LSE", "TEST_HALT")
        self.assertFalse(router.evaluate_order("UK_LSE", "HSBA", 10, 700.0, 700.0).approved)
        router.resume_venue("UK_LSE")
        self.assertTrue(router.evaluate_order("UK_LSE", "HSBA", 10, 700.0, 700.0).approved)

if __name__ == "__main__":
    unittest.main()
