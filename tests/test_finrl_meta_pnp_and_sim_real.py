import unittest
from src.api.finrl_pnp_adapter import evaluate_finrl_pnp_step
from src.safety_gate.sim_to_real_gap_guard import evaluate_sim_to_real_gap

class TestFinRlMetaPnpAndSimReal(unittest.TestCase):
    def test_sim_to_real_blocks_t0_bot_on_t25_venue(self):
        mismatch = evaluate_sim_to_real_gap(
            assumed_slippage_bps=1.0,
            realized_spread_bps=4.0,
            assumed_settlement_days=0.0,
            venue_settlement_days=2.5,
        )
        self.assertFalse(mismatch.approved)
        self.assertIn("SETTLEMENT_CYCLE_SIM_REAL_MISMATCH", mismatch.reason)

        aligned = evaluate_sim_to_real_gap(
            assumed_slippage_bps=2.0,
            realized_spread_bps=3.0,
            assumed_settlement_days=2.5,
            venue_settlement_days=2.5,
            live_liquidity_coverage=0.95,
        )
        self.assertTrue(aligned.approved)
        self.assertEqual(aligned.adjusted_size_scale, 1.0)

    def test_finrl_pnp_adapter_enforces_causality_and_s2_masking(self):
        now_ms = 1_700_000_000_000.0
        # Future state timestamp -> blocked
        leaked = evaluate_finrl_pnp_step("StableBaselines3-PPO", 0.85, "S0", now_ms, [now_ms + 50.0])
        self.assertFalse(leaked.accepted)
        self.assertIn("CAUSALITY_LOOKAHEAD_VIOLATION", leaked.reason)

        # S2 stress regime -> BUY masked to REDUCE_ONLY in PAPER_ONLY mode
        masked = evaluate_finrl_pnp_step("ElegantRL-SAC", 0.90, "S2", now_ms, [now_ms - 10.0])
        self.assertFalse(masked.accepted)
        self.assertEqual(masked.execution_mode, "PAPER_ONLY")
        self.assertEqual(masked.effective_action, "REDUCE_ONLY")

if __name__ == "__main__":
    unittest.main()
