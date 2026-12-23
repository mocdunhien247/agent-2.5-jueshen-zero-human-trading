import unittest
from src.market_physics.mxv_commodities import evaluate_mxv_margin_guard

class TestMXVCommodities(unittest.TestCase):
    def test_mxv_margin_guard_approves_safe_and_blocks_overleveraged(self):
        safe = evaluate_mxv_margin_guard("CLE", price=72.0, contracts=1, account_equity_vnd=1_000_000_000.0)
        self.assertTrue(safe["approved"])
        self.assertEqual(safe["exchange"], "MXV / NYMEX")

        risky = evaluate_mxv_margin_guard("CLE", price=72.0, contracts=5, account_equity_vnd=1_000_000_000.0)
        self.assertFalse(risky["approved"])

if __name__ == "__main__":
    unittest.main()
