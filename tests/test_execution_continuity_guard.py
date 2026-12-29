import unittest

from src.safety_gate.execution_continuity_guard import (
    DeadManSwitch,
    ExecutionMode,
    OddLotPolicy,
    build_isolated_checkpoint,
    compute_hedge_contracts,
    plan_hose_order,
    validate_runtime_invariants,
)


class TestExecutionContinuityGuard(unittest.TestCase):
    def test_live_execution_always_blocked(self):
        res = validate_runtime_invariants(
            mode=ExecutionMode.LIVE_PROXY_TARGET,
            live_execution=True,
            fail_closed=True,
        )
        self.assertFalse(res.approved)
        self.assertEqual(res.reason, "LIVE_EXECUTION_FORBIDDEN")

    def test_hose_odd_lot_defaults_to_round_down(self):
        res = plan_hose_order(255)
        self.assertTrue(res.approved)
        self.assertEqual(res.payload["even_qty"], 200)
        self.assertEqual(res.payload["dropped_odd_qty"], 55)

        rej = plan_hose_order(255, policy=OddLotPolicy.REJECT_ODD_LOT)
        self.assertFalse(rej.approved)

    def test_hedge_respects_beta_margin_and_liquidity(self):
        res = compute_hedge_contracts(
            portfolio_value=1_000_000_000,
            portfolio_beta=0.6,
            hedge_ratio=1.0,
            contract_notional=150_000_000,
            available_margin=40_000_000,
            required_margin_per_contract=25_000_000,
            hedge_book_depth_contracts=20,
        )
        self.assertTrue(res.approved)
        self.assertEqual(res.payload["approved_contracts"], 1)

    def test_isolated_checkpoint_hash_changes_on_tamper(self):
        cp1 = build_isolated_checkpoint(
            chain_head_hash="abc123",
            record_count=10,
            prev_checkpoint_hash=None,
            hmac_secret_key="local-secret",
        )
        cp2 = build_isolated_checkpoint(
            chain_head_hash="abc124",
            record_count=10,
            prev_checkpoint_hash=cp1["checkpoint_hmac_sha256"],
            hmac_secret_key="local-secret",
        )
        self.assertNotEqual(cp1["checkpoint_hmac_sha256"], cp2["checkpoint_hmac_sha256"])

    def test_dead_man_switch_triggers_cancel_all(self):
        dms = DeadManSwitch(timeout_sec=2.0)
        dms.heartbeat(now=100.0)
        self.assertTrue(dms.check(now=101.5).approved)
        trip = dms.check(now=103.0)
        self.assertFalse(trip.approved)
        self.assertEqual(trip.reason, "DEAD_MAN_SWITCH_CANCEL_ALL")


if __name__ == "__main__":
    unittest.main()
