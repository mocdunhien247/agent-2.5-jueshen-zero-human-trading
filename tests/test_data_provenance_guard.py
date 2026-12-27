import unittest
from src.market_physics.data_provenance_guard import verify_market_data_provenance

class TestDataProvenanceGuard(unittest.TestCase):
    def test_blocks_silent_source_fallback_and_empty_payload(self):
        now_ms = 1_700_000_000_000.0
        # Silent switch from DNSE_LIGHTSPEED to PUBLIC_SCRAPER -> blocked
        switched = verify_market_data_provenance(
            "DNSE_LIGHTSPEED", "PUBLIC_SCRAPER", now_ms - 100.0, now_ms,
            {"bid": 130.0, "ask": 130.5, "last": 130.0, "volume": 1000.0},
        )
        self.assertFalse(switched.valid)
        self.assertEqual(switched.error_code, "ERR_SILENT_SOURCE_SWITCH_BLOCKED")

        # Empty payload -> explicit coded error instead of silent zero
        empty = verify_market_data_provenance("DNSE_LIGHTSPEED", "DNSE_LIGHTSPEED", now_ms - 100.0, now_ms, {})
        self.assertFalse(empty.valid)
        self.assertEqual(empty.error_code, "ERR_EMPTY_MARKET_PAYLOAD")

    def test_approves_explicit_fresh_source_with_valid_schema(self):
        now_ms = 1_700_000_000_000.0
        ok = verify_market_data_provenance(
            "DNSE_LIGHTSPEED", "DNSE_LIGHTSPEED", now_ms - 120.0, now_ms,
            {"bid": 130.0, "ask": 130.5, "last": 130.0, "volume": 5000.0},
        )
        self.assertTrue(ok.valid)
        self.assertEqual(ok.error_code, "OK_PROVENANCE_VERIFIED")

if __name__ == "__main__":
    unittest.main()
