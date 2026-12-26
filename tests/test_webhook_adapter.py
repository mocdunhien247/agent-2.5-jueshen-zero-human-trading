import unittest
from src.api.webhook_adapter import normalize_external_webhook


class TestWebhookAdapter(unittest.TestCase):
    def test_tradingview_alert_normalization(self):
        tv_payload = {"ticker": "BTCUSDT", "strategy_order_action": "long", "close": 96500.0, "contracts": 0.5}
        res = normalize_external_webhook(tv_payload, source="tradingview")
        self.assertEqual(res["symbol"], "BTCUSDT")
        self.assertEqual(res["action"], "BUY")
        self.assertEqual(res["size_usd"], 48250.0)
        self.assertEqual(res["uncertainty_uq"], 0.28)

    def test_mt5_ea_vn30_short_normalization(self):
        mt5_payload = {"symbol": "VN30F1M", "order_type": "OP_SELL", "price": 1320.0, "volume": 2}
        res = normalize_external_webhook(mt5_payload, source="mt5")
        self.assertEqual(res["action"], "SHORT_VN30F")
        self.assertEqual(res["size_usd"], 2640.0)

    def test_rejects_invalid_or_zero_size_payload(self):
        with self.assertRaises(ValueError):
            normalize_external_webhook({"symbol": "BTCUSDT", "action": "HOLD", "size_usd": 1000})
        with self.assertRaises(ValueError):
            normalize_external_webhook({"symbol": "BTCUSDT", "action": "BUY", "size_usd": 0})


if __name__ == "__main__":
    unittest.main()
