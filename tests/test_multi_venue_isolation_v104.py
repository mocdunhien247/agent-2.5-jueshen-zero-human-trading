import unittest
from src.api.global_pretrade_router import GlobalPreTradeRouter

class TestMultiVenueIsolationV104(unittest.TestCase):
    def test_crypto_crash_and_halt_does_not_pollute_vn_hose_or_us_equities(self):
        router = GlobalPreTradeRouter()
        r_vn1 = router.evaluate_order("VN_HOSE", "FPT", 100, 130_000.0, 130_000.0, now_sec=1.0)
        r_us1 = router.evaluate_order("US_EQUITIES", "NVDA", 10, 140.0, 140.0, now_sec=1.0)
        self.assertTrue(r_vn1.approved)
        self.assertTrue(r_us1.approved)

        router.evaluate_order("GLOBAL_CRYPTO_247", "BTCUSDT", 1.0, 95_000.0, 95_000.0, now_sec=1.0)
        r_btc_crash = router.evaluate_order("GLOBAL_CRYPTO_247", "BTCUSDT", 1.0, 82_000.0, 95_000.0, now_sec=2.0)
        self.assertFalse(r_btc_crash.approved)
        router.halt_venue("GLOBAL_CRYPTO_247", "CRYPTO_FLASH_CRASH")

        r_vn2 = router.evaluate_order("VN_HOSE", "FPT", 100, 130_500.0, 130_000.0, now_sec=3.0)
        r_us2 = router.evaluate_order("US_EQUITIES", "NVDA", 10, 140.5, 140.0, now_sec=3.0)
        self.assertTrue(r_vn2.approved)
        self.assertTrue(r_us2.approved)
        self.assertLess(r_vn2.hmm_stress_prob, 0.25)
        self.assertLess(r_us2.hmm_stress_prob, 0.25)

if __name__ == "__main__":
    unittest.main()
