import unittest
from src.safety_gate.evidence_boundary_guard import verify_ml4t_evidence_boundary
from src.risk.conformal_position_sizer import compute_conformal_position_scale

class TestMl4t3rdEditionGuards(unittest.TestCase):
    def test_evidence_boundary_blocks_holdout_leak_and_over_searched_sharpe(self):
        leak = verify_ml4t_evidence_boundary(2.1, num_configs_tested=5, oos_observations=100, tuning_touched_holdout=True)
        self.assertFalse(leak.approved)
        self.assertIn('EVIDENCE_BOUNDARY_CONTAMINATED', leak.reason)
        overfit = verify_ml4t_evidence_boundary(1.05, num_configs_tested=500, oos_observations=60)
        self.assertFalse(overfit.approved)
        self.assertIn('RADEMACHER_MULTIPLE_TESTING_REJECT', overfit.reason)
        clean = verify_ml4t_evidence_boundary(1.65, num_configs_tested=5, oos_observations=250)
        self.assertTrue(clean.approved)

    def test_conformal_position_sizer_scales_inversely_with_uncertainty_interval(self):
        risky = compute_conformal_position_scale(0.005, conformal_quantile_radius=0.025, max_downside_floor=-0.015)
        self.assertFalse(risky.approved)
        self.assertIn('CONFORMAL_LOWER_BOUND_BREACH', risky.reason)
        tight = compute_conformal_position_scale(0.012, conformal_quantile_radius=0.008)
        self.assertTrue(tight.approved)
        self.assertGreater(tight.position_scale, 0.75)

if __name__ == '__main__':
    unittest.main()
