import unittest
from src.risk.hedge_engine import (
    MicrostructureSnapshot,
    classify_regime,
    compute_basis,
    compute_hedge_ratio,
    compute_micro_price,
    compute_ofi,
    vn30f_contracts,
)
from src.safety_gate.intent_verifier import bind_and_verify_intent


class TestHedgeAndIntentBinding(unittest.TestCase):
    def test_limit_down_t25_triggers_s2_and_vn30f_short_hedge(self):
        snap = MicrostructureSnapshot(
            spot=1283.4,
            future=1262.0,
            bid_px=1283.4,
            ask_px=1283.4,
            bid_sz=0.0,
            ask_sz=4500.0,
            prev_bid_px=1294.5,
            prev_bid_sz=50.0,
            prev_ask_px=1295.5,
            prev_ask_sz=3100.0,
            drawdown=0.070,
        )
        p_micro = compute_micro_price(snap)
        ofi = compute_ofi(snap)
        basis = compute_basis(snap)
        regime = classify_regime(snap, ofi, basis)
        h_star = compute_hedge_ratio(regime, basis, ofi, base_h=0.85)
        _, contracts = vn30f_contracts(1_000_000_000.0, h_star, snap.future)

        self.assertAlmostEqual(p_micro, 1283.4)
        self.assertLess(ofi, -1000.0)
        self.assertEqual(regime, "S2")
        self.assertGreater(contracts, 0)

    def test_cryptographic_intent_binding_blocks_non_compliant_ai_action(self):
        policy = {
            "max_notional_vnd": 1_000_000_000.0,
            "live_execution": False,
            "allowed_actions_by_regime": {"S0": ["BUY"], "S2": ["SHORT_VN30F"]},
        }
        blocked = bind_and_verify_intent(policy, "BUY", 500_000_000.0, "S2")
        self.assertFalse(blocked.is_valid)
        self.assertIn("INTENT_VIOLATION", blocked.reject_reason)

        approved = bind_and_verify_intent(policy, "SHORT_VN30F", 750_000_000.0, "S2")
        self.assertTrue(approved.is_valid)
        self.assertTrue(approved.intent_id.startswith("INTENT-"))
        self.assertEqual(len(approved.binding_sha256), 64)


if __name__ == "__main__":
    unittest.main()
