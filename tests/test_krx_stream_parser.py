import unittest
from src.market_physics.krx_stream_parser import parse_krx_websocket_frame

class TestKrxStreamParser(unittest.TestCase):
    def test_parses_compact_pipe_delimited_krx_frame(self):
        # Định dạng chuỗi rút gọn: SYMBOL|CEIL|FLOOR|REF|LAST|VOL
        tick = parse_krx_websocket_frame("FPT|149800|130200|140000|142500|125000", feed_age_ms=35.0)
        self.assertTrue(tick.is_valid)
        self.assertEqual(tick.symbol, "FPT")
        self.assertEqual(tick.last_price, 142500.0)
        self.assertEqual(tick.volume, 125000)

    def test_parses_json_krx_frame_and_blocks_band_breach(self):
        bad_tick = parse_krx_websocket_frame('{"symbol":"VCB","ceiling":98000,"floor":85200,"ref":91600,"last":99500,"volume":1000}', feed_age_ms=20.0)
        self.assertFalse(bad_tick.is_valid)
        self.assertIn("HOSE_BAND_BREACH", bad_tick.reason)

    def test_blocks_stale_websocket_feed_fail_closed(self):
        stale = parse_krx_websocket_frame("HPG|29950|26050|28000|28100|500000", feed_age_ms=2500.0)
        self.assertFalse(stale.is_valid)
        self.assertIn("STALE_KRX_FEED", stale.reason)

if __name__ == "__main__":
    unittest.main()
