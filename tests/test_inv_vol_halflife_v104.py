import unittest
from src.risk.inv_vol_and_halflife import compute_inv_vol_and_half_life

class TestInvVolHalfLifeV104(unittest.TestCase):
    def test_inverse_vol_scales_down_when_futures_vol_spikes(self):
        calm = compute_inv_vol_and_half_life(futures_vol_pct=0.012, target_vol_pct=0.012, ar1_phi=0.80)
        spike = compute_inv_vol_and_half_life(futures_vol_pct=0.036, target_vol_pct=0.012, ar1_phi=0.80)
        self.assertEqual(calm.inv_vol_hedge_weight, 1.0)
        self.assertLess(spike.inv_vol_hedge_weight, calm.inv_vol_hedge_weight)

    def test_slow_ou_half_life_triggers_lock(self):
        slow = compute_inv_vol_and_half_life(futures_vol_pct=0.012, ar1_phi=0.98, max_half_life_bars=20.0)
        self.assertTrue(slow.slow_recovery_lock)
        self.assertGreater(slow.ou_half_life_bars, 20.0)

if __name__ == "__main__":
    unittest.main()
