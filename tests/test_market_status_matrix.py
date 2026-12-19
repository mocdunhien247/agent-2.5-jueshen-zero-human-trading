import unittest
from app import resolve_market_status


class TestMarketStatusMatrix(unittest.TestCase):
    def test_crypto_live_when_fresh(self):
        res = resolve_market_status("CRYPTO", age_sec=1.2, live_enabled=True)
        self.assertEqual(res["mode"], "LIVE")
        self.assertEqual(res["reason"], "LIVE_1S_FRESH")

    def test_non_crypto_defaults_to_paper_when_fresh(self):
        for m in ("VN", "US", "JP/KR/HK"):
            res = resolve_market_status(m, age_sec=2.0, live_enabled=True)
            self.assertEqual(res["mode"], "PAPER")
            self.assertEqual(res["reason"], "HUMAN_PAPER_GUARD")

    def test_fail_closed_locks_on_stale_or_invalid_age(self):
        for bad_age in (None, -1, float("nan"), float("inf"), 99.0):
            res = resolve_market_status("CRYPTO", age_sec=bad_age, live_enabled=True)
            self.assertEqual(res["mode"], "LOCKED")

    def test_disabled_feed_uses_paper_for_known_markets(self):
        res = resolve_market_status("VN", age_sec=None, live_enabled=False)
        self.assertEqual(res["mode"], "PAPER")
        self.assertEqual(res["reason"], "FEED_DISABLED")


if __name__ == "__main__":
    unittest.main()

    def test_matrix_matches_stale_and_live_feed(self):
        from app import build_market_status_matrix
        rows = build_market_status_matrix(
            {"CRYPTO": 2.0, "VN": 120.0},
            live_enabled=True,
            stale_threshold_sec=15.0,
        )
        by_m = {r["market"]: r for r in rows}
        self.assertEqual(by_m["CRYPTO"]["mode"], "LIVE")
        self.assertFalse(by_m["CRYPTO"]["is_stale"])
        self.assertEqual(by_m["VN"]["mode"], "LOCKED")
        self.assertTrue(by_m["VN"]["is_stale"])
        self.assertEqual(by_m["US"]["mode"], "LOCKED")
        self.assertEqual(by_m["JP/KR/HK"]["mode"], "LOCKED")
