import unittest
from src.market_physics.krx_message_broker import InMemoryMarketMessageBroker

class TestKrxMessageBroker(unittest.TestCase):
    def test_dual_channel_publish_and_fresh_consume(self):
        broker = InMemoryMarketMessageBroker(max_queue_per_topic=16)
        broker.publish("KRX.TICK.FPT", {"last": 142500}, channel_type="FAST_WEBSOCKET", now_ms=1000.0)
        broker.publish("MACRO.NEWS.VN", {"headline": "KRX Go-Live"}, channel_type="SLOW_CRAWLER", now_ms=1000.0)
        tick = broker.consume_latest("KRX.TICK.FPT", max_age_ms=500.0, now_ms=1200.0)
        self.assertIsNotNone(tick)
        self.assertEqual(tick.payload["last"], 142500)

    def test_fail_closed_returns_none_on_expired_message(self):
        broker = InMemoryMarketMessageBroker()
        broker.publish("KRX.TICK.HPG", {"last": 28100}, now_ms=1000.0)
        stale = broker.consume_latest("KRX.TICK.HPG", max_age_ms=2000.0, now_ms=3500.0)
        self.assertIsNone(stale)

if __name__ == "__main__":
    unittest.main()
