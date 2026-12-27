import unittest
from src.execution.smart_order_router import SmartOrderRouter

class TestRouterOtrComplianceV101(unittest.TestCase):
    def test_hose_even_and_odd_lot_split(self):
        plan = SmartOrderRouter.plan_hose_lot_split(345)
        self.assertEqual(plan.even_lot_shares, 300)
        self.assertEqual(plan.odd_lot_shares, 45)
        self.assertEqual(plan.total_orders, 2)

    def test_modify_budget_and_emergency_cancel_bypass(self):
        router = SmartOrderRouter(max_otr_ratio=10.0, max_modifies_per_order=2)
        router.infra_guard.record_fill(10)
        ok1, _ = router.infra_guard.check_and_record_modify("ORD-1")
        ok2, _ = router.infra_guard.check_and_record_modify("ORD-1")
        ok3, reason3 = router.infra_guard.check_and_record_modify("ORD-1")
        self.assertTrue(ok1 and ok2)
        self.assertFalse(ok3)
        self.assertIn("MODIFY_BUDGET_EXCEEDED", reason3)

        ok_emg, _ = router.infra_guard.check_and_record_modify("ORD-1", is_emergency_cancel=True)
        self.assertTrue(ok_emg)

    def test_otr_throttle_blocks_new_slices_when_ratio_exceeded(self):
        router = SmartOrderRouter(max_otr_ratio=5.0)
        for _ in range(6):
            router.infra_guard.record_new_order()
        plan = router.plan_execution(10_000.0, 100_000.0, 2.0)
        self.assertEqual(plan.strategy, "THROTTLED_OTR")
        self.assertEqual(plan.slices, 0)

if __name__ == "__main__":
    unittest.main()
