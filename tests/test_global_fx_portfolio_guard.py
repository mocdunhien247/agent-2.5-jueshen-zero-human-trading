import unittest
from src.risk.global_fx_portfolio_guard import evaluate_global_fx_portfolio_exposure
from src.api.global_pretrade_router import GlobalPreTradeRouter

class TestGlobalFxPortfolioGuard(unittest.TestCase):
    def test_normalizes_jpy_and_vnd_orders_against_usd_nav(self):
        # 200 cổ phiếu Nhật giá 3,500 JPY = 700,000 JPY (~4,472.84 USD) trên NAV 50,000 USD
        jp_res = evaluate_global_fx_portfolio_exposure(
            exchange_code="JP_TSE",
            native_notional=700_000.0,
            current_global_exposure_usd=10_000.0,
            total_nav_usd=50_000.0,
        )
        self.assertTrue(jp_res.approved)
        self.assertEqual(jp_res.native_currency, "JPY")
        self.assertAlmostEqual(jp_res.order_usd_equiv, 700_000.0 / 156.5, places=1)

    def test_blocks_when_cross_currency_exposure_exceeds_global_nav_cap(self):
        # Lệnh 1.5 tỷ VND (~58,939 USD) cộng với 30,000 USD hiện tại > 80% của 100,000 USD NAV
        router = GlobalPreTradeRouter()
        blocked = router.evaluate_order(
            exchange_code="VN_HOSE",
            symbol="FPT",
            qty=10000,
            price=150000.0,
            ref_price=145000.0,
            now_sec=20.0,
            total_nav_usd=100_000.0,
            current_global_exposure_usd=30_000.0,
        )
        self.assertFalse(blocked.approved)
        self.assertIn("GLOBAL_NAV_CAP_EXCEEDED", blocked.reason)

if __name__ == "__main__":
    unittest.main()
