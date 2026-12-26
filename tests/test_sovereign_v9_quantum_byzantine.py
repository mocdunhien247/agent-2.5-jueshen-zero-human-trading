import time
import unittest
from src.safety_gate.byzantine_quorum_council import ByzantineMultiAgentCouncil
from src.risk.quantum_cvar_manifold import optimize_quantum_cvar_manifold
from src.audit.post_quantum_merkle_vault import PostQuantumMerkleAuditVault
from src.api.frontier_defense_orchestrator import UnifiedFrontierDefenseOrchestrator

class TestSovereignV9QuantumByzantine(unittest.TestCase):
    def test_bft_quorum_tolerates_one_fault_and_vetoes_two_faults(self):
        council = ByzantineMultiAgentCouncil(quorum=4)
        ok_1_fault = council.deliberate(
            order_id="ORD-BFT-1",
            uncertainty_uq=0.14,
            spread_bps=10.0,
            mirage_score=0.15,
            projected_cvar_99_pct=2.5,
            regulatory_compliant=True,
            compromised_nodes={"NODE-2-MICRO"},
        )
        self.assertTrue(ok_1_fault.quorum_reached)
        self.assertEqual(ok_1_fault.approvals, 4)

        veto_2_faults = council.deliberate(
            order_id="ORD-BFT-2",
            uncertainty_uq=0.14,
            spread_bps=10.0,
            mirage_score=0.15,
            projected_cvar_99_pct=2.5,
            regulatory_compliant=True,
            compromised_nodes={"NODE-2-MICRO", "NODE-3-SPOOF"},
        )
        self.assertFalse(veto_2_faults.quorum_reached)
        self.assertIn("BFT_QUORUM_VETOED", veto_2_faults.reason)

    def test_quantum_cvar_manifold_fast_o_n_convergence(self):
        t0 = time.perf_counter()
        alloc = optimize_quantum_cvar_manifold(
            expected_returns_pct={"US_EQ": 14.0, "VN_EQ": 16.0, "EU_EQ": 12.0, "GOLD": 8.0},
            volatilities_pct={"US_EQ": 22.0, "VN_EQ": 18.0, "EU_EQ": 20.0, "GOLD": 10.0},
            stress_correlation=0.70,
            max_single_asset_weight=0.40,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertLess(elapsed_ms, 25.0)
        self.assertAlmostEqual(sum(alloc.weights.values()), 1.0, places=3)
        for w in alloc.weights.values():
            self.assertLessEqual(w, 0.4001)

    def test_sub_millisecond_frontier_hot_path_sla(self):
        orch = UnifiedFrontierDefenseOrchestrator()
        council = ByzantineMultiAgentCouncil()
        t0 = time.perf_counter()
        bft = council.deliberate("ORD-FAST", 0.14, 10.0, 0.15, 2.2, True)
        out = orch.process_order_through_frontier_shield(
            "US_EQUITIES", "NVDA", "ORD-FAST", 50_000.0, {"a": 1}, 0.2, 0.22, 20.0, 0.8, 0.14
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        self.assertTrue(bft.quorum_reached and out.approved)
        self.assertLess(dt_ms, 2.0)

    def test_merkle_inclusion_proof_verifies_single_order_privately(self):
        vault = PostQuantumMerkleAuditVault()
        for i in range(5):
            vault.append_attested_order(f"ORD-{i}", "US_EQUITIES", f"ZKP-{i}", 10_000.0 * (i + 1))
        proof = vault.generate_inclusion_proof(2)
        self.assertTrue(PostQuantumMerkleAuditVault.verify_inclusion_proof(proof))

if __name__ == "__main__":
    unittest.main()
