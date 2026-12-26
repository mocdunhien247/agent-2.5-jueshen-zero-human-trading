import unittest
from src.api.webhook_adapter import normalize_external_webhook
from src.safety_gate.correlation_guard import check_portfolio_correlation_concentration
from src.ui.cyber_layout import _jueshen_ood_and_sizing

class TestCtraderBondAndCorrelation(unittest.TestCase):
    def test_ctrader_fix_json_webhook_normalization(self):
        ct_payload = {"symbolName": "VN30F1M", "tradeSide": "SELL", "executionPrice": 1325.0, "volumeInUnits": 3}
        res = normalize_external_webhook(ct_payload, source="ctrader")
        self.assertEqual(res["source"], "ctrader")
        self.assertEqual(res["action"], "SHORT_VN30F")
        self.assertEqual(res["size_usd"], 3975.0)

    def test_bond_etf_duration_risk_sizing(self):
        res = _jueshen_ood_and_sizing(0.15, 1_000_000_000, 25_000.0, stop_loss_pct=0.01, risk_pct=0.01, asset_class="BOND_ETF")
        self.assertFalse(res["ood_alert"])
        self.assertGreater(res["max_qty"], 0)
        self.assertIn("Duration 6.5y", res["summary_text"])

    def test_correlation_guard_blocks_high_beta_concentration(self):
        # Đã nắm giữ $35,000 ETHUSDT trong nhóm HIGH_BETA_DIGITAL (35% NAV $100k), đề xuất mua thêm $10,000 BTCUSDT -> 45% > 40% -> CHẶN
        ok, share, reason = check_portfolio_correlation_concentration("BTCUSDT", 10_000.0, 100_000.0, {"HIGH_BETA_DIGITAL": 35_000.0})
        self.assertFalse(ok)
        self.assertEqual(share, 0.45)
        self.assertIn("BLOCKED_CORRELATION_CONCENTRATION", reason)

if __name__ == "__main__":
    unittest.main()
