from datetime import datetime, timezone
import unittest
from src.market_physics.multi_market_normalizer import standardize_cross_market_bar

class TestMultiMarketNormalizer(unittest.TestCase):
    def test_scale_invariance_across_btc_vnm_and_eurusd(self):
        # Mon 2026-12-28 03:00 UTC -> 10:00 ICT (VN_HOSE open), 03:00 UTC (Crypto 24/7 open, FX 24/5 open)
        ts = datetime(2026, 12, 28, 3, 0, tzinfo=timezone.utc)

        # All 3 assets rose +1.0% despite radically different raw prices (90,000 USD vs 65,000 VND vs 1.08 USD)
        btc = standardize_cross_market_bar("GLOBAL_CRYPTO_247", "BTCUSDT", ts, 90_000.0, 91_000.0, 89_800.0, 90_900.0, 90_000.0, 0.02)
        vnm = standardize_cross_market_bar("VN_HOSE", "VNM", ts, 65_000.0, 65_800.0, 64_900.0, 65_650.0, 65_000.0, 0.02)
        eur = standardize_cross_market_bar("GLOBAL_FX_SPOT", "EURUSD", ts, 1.0800, 1.0920, 1.0790, 1.0908, 1.0800, 0.02)

        for pkt in (btc, vnm, eur):
            self.assertTrue(pkt.valid)
            self.assertAlmostEqual(pkt.close_ret_pct, 1.0, places=3)
            self.assertAlmostEqual(pkt.return_z_score, 0.5, places=3)
            self.assertEqual(pkt.timestamp_utc, "2026-12-28T03:00:00Z")
            self.assertEqual(pkt.market_session, "CONTINUOUS_OPEN")

        self.assertEqual(btc.asset_class, "CRYPTO")
        self.assertEqual(vnm.asset_class, "EQUITIES")
        self.assertEqual(eur.asset_class, "FOREX")
        self.assertIn("SETTLEMENT=T+2.5", vnm.llm_context_header)

    def test_marks_closed_session_and_rejects_corrupt_ohlc(self):
        sat = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)
        closed_vn = standardize_cross_market_bar("VN_HOSE", "FPT", sat, 130_000.0, 131_000.0, 129_500.0, 130_500.0, 130_000.0)
        self.assertTrue(closed_vn.valid)
        self.assertEqual(closed_vn.market_session, "CLOSED")

        bad = standardize_cross_market_bar("US_EQUITIES", "AAPL", sat, 200.0, 190.0, 195.0, 198.0, 200.0)
        self.assertFalse(bad.valid)

if __name__ == "__main__":
    unittest.main()
