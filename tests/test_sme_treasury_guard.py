import unittest
from src.safety_gate.sme_treasury_guard import evaluate_sme_treasury_allocation

class TestSmeTreasuryGuard(unittest.TestCase):
    def test_approves_safe_cash_allocation_within_20_pct_cap(self):
        res = evaluate_sme_treasury_allocation(
            idle_working_capital_vnd=5_000_000_000.0,
            current_equity_exposure_vnd=400_000_000.0,
            proposed_order_vnd=300_000_000.0,
            max_treasury_allocation_pct=20.0,
        )
        self.assertTrue(res.approved)
        self.assertEqual(res.allocation_ratio_pct, 14.0)
        self.assertEqual(res.remaining_budget_vnd, 300_000_000.0)

    def test_blocks_margin_and_over_allocation_for_sme(self):
        m_res = evaluate_sme_treasury_allocation(5_000_000_000.0, 0.0, 200_000_000.0, is_leveraged_or_margin=True)
        self.assertFalse(m_res.approved)
        self.assertEqual(m_res.reason, "SME_TREASURY_MARGIN_FORBIDDEN")

        cap_res = evaluate_sme_treasury_allocation(5_000_000_000.0, 800_000_000.0, 350_000_000.0, max_treasury_allocation_pct=20.0)
        self.assertFalse(cap_res.approved)
        self.assertIn("SME_TREASURY_CAP_EXCEEDED", cap_res.reason)

if __name__ == "__main__":
    unittest.main()
