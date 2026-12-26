import unittest
from src.safety_gate.friction_guard import check_net_edge_above_friction, compute_total_friction_bps

class TestFrictionGuard(unittest.TestCase):
    def test_total_friction_formula(self):
        # Commission 2.0 + Half-Spread (3.0 / 2 = 1.5) + Slippage 1.5 = 5.0 bps
        self.assertEqual(compute_total_friction_bps(2.0, 3.0, 1.5), 5.0)

    def test_blocks_when_expected_edge_below_total_friction(self):
        ok, fric, reason = check_net_edge_above_friction(4.5, commission_bps=2.0, spread_bps=3.0, slippage_bps=1.5)
        self.assertFalse(ok)
        self.assertEqual(fric, 5.0)
        self.assertIn("BLOCKED_NEGATIVE_NET_EDGE_FRICTION", reason)

    def test_approves_when_expected_edge_exceeds_friction(self):
        ok, fric, reason = check_net_edge_above_friction(8.5, commission_bps=2.0, spread_bps=3.0, slippage_bps=1.5)
        self.assertTrue(ok)
        self.assertIn("NET_EDGE_OK(+3.50bps)", reason)

if __name__ == "__main__":
    unittest.main()
