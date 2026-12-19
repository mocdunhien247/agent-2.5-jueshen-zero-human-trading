import json
import os
import unittest
from unittest.mock import patch

from src.market_physics import board_feed


class _FakeResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._raw = json.dumps(payload).encode("utf-8")
        self.status = status

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestLiveBoardFeed(unittest.TestCase):
    def setUp(self):
        board_feed._LIVE_CACHE.clear()

    def tearDown(self):
        board_feed._LIVE_CACHE.clear()

    def test_binance_live_feed_returns_live_1s_payload(self):
        fake = _FakeResponse({"symbol": "BTCUSDT", "bidPrice": "47136.00", "askPrice": "47138.00"})
        with patch.dict(os.environ, {"JUSHEN_LIVE_FEED": "1"}, clear=False):
            with patch("urllib.request.urlopen", return_value=fake):
                res = board_feed.fetch_live_board_row("BTCUSDT")
        self.assertIsNotNone(res)
        src, payload = res
        self.assertEqual(src, "LIVE_1S_BINANCE")
        self.assertEqual(payload["symbol"], "BTCUSDT")
        self.assertAlmostEqual(payload["match_price"], 47137.0, places=2)

    def test_non_crypto_symbol_returns_stale_feed_fail_closed(self):
        old_ts = 1700000000.0
        fake = _FakeResponse({
            "chart": {
                "result": [{
                    "meta": {
                        "regularMarketPrice": 100.0,
                        "chartPreviousClose": 98.0,
                        "regularMarketTime": old_ts,
                    }
                }]
            }
        })
        with patch.dict(os.environ, {"JUSHEN_LIVE_FEED": "1"}, clear=False):
            with patch("urllib.request.urlopen", return_value=fake):
                res = board_feed.fetch_live_board_row("FPT.VN")
        self.assertIsNotNone(res)
        src, payload = res
        self.assertEqual(src, "STALE_FEED")
        self.assertEqual(payload["symbol"], "FPT.VN")

    def test_ttl_cache_avoids_second_network_call(self):
        fake = _FakeResponse({"symbol": "BTCUSDT", "bidPrice": "47136.00", "askPrice": "47138.00"})
        with patch.dict(os.environ, {"JUSHEN_LIVE_FEED": "1"}, clear=False):
            with patch("urllib.request.urlopen", return_value=fake) as mock_open:
                r1 = board_feed.fetch_live_board_row("BTCUSDT", ttl_sec=5.0)
                r2 = board_feed.fetch_live_board_row("BTCUSDT", ttl_sec=5.0)
        self.assertIsNotNone(r1)
        self.assertIsNotNone(r2)
        self.assertEqual(r1[0], "LIVE_1S_BINANCE")
        self.assertEqual(r2[0], "LIVE_1S_BINANCE")
        self.assertEqual(mock_open.call_count, 1)

    def test_disabled_live_feed_returns_none_without_network(self):
        with patch.dict(os.environ, {"JUSHEN_LIVE_FEED": "0"}, clear=False):
            with patch("urllib.request.urlopen") as mock_open:
                res = board_feed.fetch_live_board_row("BTCUSDT")
        self.assertIsNone(res)
        self.assertEqual(mock_open.call_count, 0)

    def test_expired_ttl_refetches_and_updates_cache(self):
        board_feed._LIVE_CACHE.clear()
        resp1 = _FakeResponse({"symbol": "BTCUSDT", "bidPrice": "47100.00", "askPrice": "47102.00"})
        resp2 = _FakeResponse({"symbol": "BTCUSDT", "bidPrice": "47200.00", "askPrice": "47202.00"})
        now = [1000.0]

        class _FakeClock:
            @staticmethod
            def time():
                return now[0]

            @staticmethod
            def monotonic():
                return now[0]

        with patch.dict(os.environ, {"JUSHEN_LIVE_FEED": "1"}, clear=False):
            with patch("src.market_physics.board_feed._time", _FakeClock):
                with patch("urllib.request.urlopen", side_effect=[resp1, resp2]) as mock_open:
                    r1 = board_feed.fetch_live_board_row("BTCUSDT", ttl_sec=1.0)
                    now[0] += 10.0
                    r2 = board_feed.fetch_live_board_row("BTCUSDT", ttl_sec=1.0)
        self.assertIsNotNone(r1)
        self.assertIsNotNone(r2)
        self.assertEqual(mock_open.call_count, 2)
        self.assertAlmostEqual(r1[1]["match_price"], 47101.0, places=2)
        self.assertAlmostEqual(r2[1]["match_price"], 47201.0, places=2)

    def test_network_error_with_cached_entry_returns_stale_offline(self):
        board_feed._LIVE_CACHE["ETHUSDT"] = (
            0.0,
            {"symbol": "ETHUSDT", "match_price": 2450.0, "tick_ts": 1700000000.0, "source": "LIVE_1S_BINANCE"},
        )
        with patch.dict(os.environ, {"JUSHEN_LIVE_FEED": "1"}, clear=False):
            with patch("urllib.request.urlopen", side_effect=TimeoutError("timeout")):
                res = board_feed.fetch_live_board_row("ETHUSDT")
        self.assertIsNotNone(res)
        src_tag, payload = res
        self.assertEqual(src_tag, "STALE_OFFLINE")
        self.assertEqual(payload["source"], "STALE_OFFLINE")

    def test_network_error_falls_back_safely_without_raising(self):
        with patch.dict(os.environ, {"JUSHEN_LIVE_FEED": "1"}, clear=False):
            with patch("urllib.request.urlopen", side_effect=TimeoutError("timeout")):
                res = board_feed.fetch_live_board_row("ETHUSDT")
        self.assertIsNone(res)


if __name__ == "__main__":
    unittest.main()
