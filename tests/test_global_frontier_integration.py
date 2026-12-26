import unittest
from src.api.global_pretrade_router import GlobalPreTradeRouter

class TestGlobalFrontierIntegration(unittest.TestCase):
    def test_global_router_attaches_zk_proof_and_blocks_cross_venue_mirage(self):
        router = GlobalPreTradeRouter()
        ok = router.evaluate_order(
            exchange_code="US_EQUITIES",
            symbol="MSFT",
            qty=10,
            price=420.0,
            ref_price=418.0,
            now_sec=10.0,
            secret_strategy_params={"alpha_weight": 0.91},
        )
        self.assertTrue(ok.approved)
        self.assertIsNotNone(ok.zk_proof_id)
        self.assertTrue(ok.zk_proof_id.startswith("ZKP-"))

        # Giả lập bẫy thanh khoản trên thị trường quốc tế -> tự động chặn & cứu vốn qua Hộp Đen
        trap = router.evaluate_order(
            exchange_code="GLOBAL_CRYPTO_247",
            symbol="SOLUSDT",
            qty=500,
            price=200.0,
            ref_price=196.0,
            now_sec=11.0,
            spot_price_jump_pct=0.05,
            perp_or_futures_jump_pct=1.90,
            order_cancel_rate_pct=93.0,
            real_executed_volume_ratio=0.07,
        )
        self.assertFalse(trap.approved)
        self.assertGreater(trap.capital_saved_usd, 0.0)
        self.assertIn("ADVERSARIAL_LIQUIDITY_MIRAGE_BLOCKED", trap.reason)

if __name__ == "__main__":
    unittest.main()
