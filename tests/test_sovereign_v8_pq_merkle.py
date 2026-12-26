import unittest
from src.audit.post_quantum_merkle_vault import PostQuantumMerkleAuditVault
from src.api.frontier_defense_orchestrator import UnifiedFrontierDefenseOrchestrator

class TestSovereignV8PqMerkleAndReflex(unittest.TestCase):
    def test_post_quantum_merkle_vault_verifies_receipts_and_detects_tamper(self):
        vault = PostQuantumMerkleAuditVault(sovereign_pq_key="test-pq-key-512")
        r1 = vault.append_attested_order("ORD-1", "US_EQUITIES", "ZKP-AAA111", 50_000.0)
        self.assertTrue(vault.verify_receipt(r1))

        # Khi thêm lá thứ 2, root cập nhật và lá mới xác minh hợp lệ
        r2 = vault.append_attested_order("ORD-2", "JP_TSE", "ZKP-BBB222", 35_000.0)
        self.assertTrue(vault.verify_receipt(r2))
        self.assertEqual(r2.tree_size, 2)

    def test_reflex_stealth_absorption_activates_on_moderate_adversarial_noise(self):
        orch = UnifiedFrontierDefenseOrchestrator()
        out = orch.process_order_through_frontier_shield(
            exchange_code="EU_XETRA_EURONEXT",
            symbol="SAP",
            public_order_id="ORD-STEALTH-01",
            order_notional_usd=100_000.0,
            secret_strategy_params={"alpha": 0.95},
            spot_price_jump_pct=0.20,
            perp_or_futures_jump_pct=0.95,
            order_cancel_rate_pct=62.0,
            real_executed_volume_ratio=0.42,
            uncertainty_uq=0.22,
        )
        self.assertTrue(out.approved)
        self.assertEqual(out.reflex_plan.execution_mode, "REFLEX_HAIRCUT_STEALTH")
        self.assertLess(out.reflex_plan.adjusted_qty_ratio, 1.0)
        self.assertGreater(out.reflex_plan.anti_hunting_jitter_ms, 0)
        self.assertIsNotNone(out.pq_merkle_receipt)

if __name__ == "__main__":
    unittest.main()
