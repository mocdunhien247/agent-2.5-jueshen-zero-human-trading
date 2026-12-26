import unittest
from src.api.frontier_defense_orchestrator import UnifiedFrontierDefenseOrchestrator

class TestFrontierDefenseOrchestrator(unittest.TestCase):
    def test_issues_zk_proof_on_organic_liquidity(self):
        orch = UnifiedFrontierDefenseOrchestrator()
        out = orch.process_order_through_frontier_shield(
            exchange_code="US_EQUITIES",
            symbol="AAPL",
            public_order_id="ORD-101",
            order_notional_usd=25_000.0,
            secret_strategy_params={"secret_factor": 0.88},
            spot_price_jump_pct=0.20,
            perp_or_futures_jump_pct=0.22,
            order_cancel_rate_pct=30.0,
            real_executed_volume_ratio=0.70,
        )
        self.assertTrue(out.approved)
        self.assertIsNotNone(out.zk_proof)
        self.assertFalse(out.zk_proof.strategy_secret_exposed)

    def test_blocks_mirage_records_counterfactual_savings_and_self_heals(self):
        orch = UnifiedFrontierDefenseOrchestrator()
        init_uq = orch.blackbox.active_uq_cap
        init_mirage = orch.blackbox.active_mirage_cap

        out = orch.process_order_through_frontier_shield(
            exchange_code="GLOBAL_CRYPTO_247",
            symbol="ETHUSDT",
            public_order_id="ORD-202",
            order_notional_usd=100_000.0,
            secret_strategy_params={"secret_factor": 0.88},
            spot_price_jump_pct=0.05,
            perp_or_futures_jump_pct=1.75,
            order_cancel_rate_pct=91.0,
            real_executed_volume_ratio=0.09,
        )
        self.assertFalse(out.approved)
        self.assertIsNotNone(out.blackbox_record)
        self.assertGreater(out.blackbox_record.capital_saved_usd, 0.0)
        # Xác nhận cơ chế tự chữa lành đã tự siết chặt ngưỡng bảo vệ
        self.assertLess(orch.blackbox.active_uq_cap, init_uq)
        self.assertLess(orch.blackbox.active_mirage_cap, init_mirage)

if __name__ == "__main__":
    unittest.main()
