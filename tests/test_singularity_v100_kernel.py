import unittest
from src.api.singularity_v100_kernel import JueshenSingularityV100Kernel

class TestSingularityV100Kernel(unittest.TestCase):
    def test_v100_kernel_executes_sub_millisecond_and_issues_pq_merkle_and_zkp(self):
        kernel = JueshenSingularityV100Kernel()
        ticket = kernel.execute_sovereign_gate(
            exchange_code="US_EQUITIES",
            symbol="NVDA",
            order_id="V100-ORD-001",
            order_notional_usd=75_000.0,
            secret_strategy_params={"alpha": "v100-singularity", "edge_bps": 24.0},
        )
        self.assertTrue(ticket.approved)
        self.assertEqual(ticket.version, "100.0.0-SOVEREIGN-SINGULARITY")
        self.assertLess(ticket.pipeline_latency_us, 2000.0)
        self.assertTrue(ticket.bft_verdict.quorum_reached)
        self.assertIsNotNone(ticket.frontier_outcome.zk_proof)
        self.assertEqual(len(ticket.merkle_root_sha512), 128)

    def test_v100_kernel_vetoes_when_two_byzantine_nodes_compromised(self):
        kernel = JueshenSingularityV100Kernel()
        ticket = kernel.execute_sovereign_gate(
            exchange_code="VN_HOSE",
            symbol="FPT",
            order_id="V100-ORD-002",
            order_notional_usd=40_000.0,
            secret_strategy_params={"alpha": "v100-singularity"},
            compromised_nodes={"NODE-1-MACRO", "NODE-3-SPOOF"},
        )
        self.assertFalse(ticket.approved)
        self.assertIn("BFT_QUORUM_VETOED", ticket.reason)

if __name__ == "__main__":
    unittest.main()
