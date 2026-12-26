import unittest
from src.api.global_pretrade_router import GlobalPreTradeRouter

class TestGlobalPreTradeRouter(unittest.TestCase):
    def test_routes_and_enforces_rules_across_global_exchanges(self):
        router = GlobalPreTradeRouter()
        us_ok = router.evaluate_order("US_EQUITIES", "NVDA", qty=1.5, price=135.0, ref_price=134.0, leverage=1.0, now_sec=10.0)
        self.assertTrue(us_ok.approved)
        self.assertEqual(us_ok.settlement_cycle, "T+1")

        eu_ok = router.evaluate_order("EU_XETRA_EURONEXT", "SAP", qty=10, price=240.0, ref_price=239.0, leverage=1.0, now_sec=11.0)
        self.assertTrue(eu_ok.approved)
        self.assertIn("MiFID II", eu_ok.regulator)

        ood_block = router.evaluate_order("HK_HKEX", "0700.HK", qty=100, price=410.0, ref_price=408.0, uncertainty_uq=0.42, now_sec=12.0)
        self.assertFalse(ood_block.approved)
        self.assertIn("OOD_REGIME_DRIFT_BLOCKED", ood_block.reason)

    def test_enforces_per_exchange_anti_spam_throttle(self):
        router = GlobalPreTradeRouter()
        self.assertTrue(router.evaluate_order("VN_HOSE", "FPT", 100, 140000, 140000, now_sec=50.1).approved)
        self.assertTrue(router.evaluate_order("VN_HOSE", "FPT", 100, 140000, 140000, now_sec=50.4).approved)
        third = router.evaluate_order("VN_HOSE", "FPT", 100, 140000, 140000, now_sec=50.8)
        self.assertFalse(third.approved)
        self.assertIn("SSC_HFT_SPAM_BLOCKED_1S", third.reason)

if __name__ == "__main__":
    unittest.main()
