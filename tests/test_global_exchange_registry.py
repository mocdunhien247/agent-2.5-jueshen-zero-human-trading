import unittest
from src.market_physics.global_exchange_registry import (
    GLOBAL_EXCHANGES,
    validate_global_exchange_order,
)

class TestGlobalExchangeRegistry(unittest.TestCase):
    def test_all_seven_major_global_exchanges_registered(self):
        expected = {
            "VN_HOSE",
            "US_EQUITIES",
            "US_CME_FUTURES",
            "EU_XETRA_EURONEXT",
            "JP_TSE",
            "HK_HKEX",
            "GLOBAL_CRYPTO_247",
        }
        self.assertTrue(expected.issubset(set(GLOBAL_EXCHANGES.keys())))

    def test_enforces_us_t1_fractional_and_blocks_margin_on_cash(self):
        ok = validate_global_exchange_order("US_EQUITIES", qty=2.5, price=185.0, ref_price=182.0, leverage=1.0)
        self.assertTrue(ok.approved)
        self.assertEqual(ok.settlement_cycle, "T+1")
        self.assertEqual(ok.normalized_qty, 2.5)

        blocked = validate_global_exchange_order("US_EQUITIES", qty=10, price=185.0, ref_price=182.0, leverage=2.0)
        self.assertFalse(blocked.approved)
        self.assertIn("LEVERAGE_EXCEEDS_REGIME_CAP", blocked.reason)

    def test_enforces_japan_tse_100_share_unit_and_vn_hose_band(self):
        jp_bad = validate_global_exchange_order("JP_TSE", qty=50, price=3200.0, ref_price=3150.0, leverage=1.0)
        self.assertFalse(jp_bad.approved)
        self.assertEqual(jp_bad.reason, "JP_TSE_REQUIRES_100_SHARE_TANGEN_LOT")

        jp_ok = validate_global_exchange_order("JP_TSE", qty=200, price=3200.0, ref_price=3150.0, leverage=1.0)
        self.assertTrue(jp_ok.approved)

        vn_band = validate_global_exchange_order("VN_HOSE", qty=100, price=110.0, ref_price=100.0, leverage=1.0)
        self.assertFalse(vn_band.approved)
        self.assertIn("DAILY_PRICE_BAND_BREACH", vn_band.reason)

if __name__ == "__main__":
    unittest.main()
