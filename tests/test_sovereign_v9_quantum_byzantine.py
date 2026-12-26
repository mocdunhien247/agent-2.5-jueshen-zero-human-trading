import unittest
from src.safety_gate.byzantine_quorum_council import ByzantineMultiAgentCouncil
from src.risk.quantum_cvar_manifold import optimize_quantum_cvar_manifold
from src.audit.post_quantum_merkle_vault import PostQuantumMerkleAuditVault

class TestSovereignV9QuantumByzantine(unittest.TestCase):
    def test_bft_quorum_tolerates_one_fault_and_vetoes_two_faults(self):
        council = ByzantineMultiAgentCouncil(quorum=4)
        # 1 nút bị nhiễm độc -> vẫn đạt 4/5 phiếu thuận hợp lệ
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

        # 2 nút bị lỗi/tấn công -> lập tức phủ quyết toàn hệ thống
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

    def test_quantum_cvar_manifold_respects_weight_caps_and_sums_to_one(self):
        alloc = optimize_quantum_cvar_manifold(
            expected_returns_pct={"US_EQ": 14.0, "VN_EQ": 16.0, "EU_EQ": 12.0, "GOLD": 8.0},
            volatilities_pct={"US_EQ": 22.0, "VN_EQ": 18.0, "EU_EQ": 20.0, "GOLD": 10.0},
            stress_correlation=0.70,
            max_single_asset_weight=0.40,
        )
        self.assertAlmostEqual(sum(alloc.weights.values()), 1.0, places=3)
        for w in alloc.weights.values():
            self.assertLessEqual(w, 0.4001)
            self.assertGreaterEqual(w, 0.0)

    def test_merkle_inclusion_proof_verifies_single_order_privately(self):
        vault = PostQuantumMerkleAuditVault()
        for i in range(5):
            vault.append_attested_order(f"ORD-{i}", "US_EQUITIES", f"ZKP-{i}", 10_000.0 * (i + 1))
        proof = vault.generate_inclusion_proof(2)
        self.assertTrue(PostQuantumMerkleAuditVault.verify_inclusion_proof(proof))

        tampered = dict(proof)
        tampered["leaf_hash_sha512"] = "0" * 128
        self.assertFalse(PostQuantumMerkleAuditVault.verify_inclusion_proof(tampered))

if __name__ == "__main__":
    unittest.main()
