import unittest
from src.execution.cost_aware_scheduler import evaluate_execution_timing
from src.market_physics.hurst_regime import RollingHurstEstimator
from src.risk.hmm_regime_detector import OnlineTwoStateHMM
from src.risk.recovery_stoploss import compute_drawdown_recovery_budget

class TestQuantConnectShieldV104(unittest.TestCase):
    def test_online_two_state_hmm_detects_stress_jump(self):
        hmm = OnlineTwoStateHMM()
        for _ in range(5):
            p = hmm.update(0.001)
        self.assertLess(p, 0.2)
        p_shock = hmm.update(-0.045)
        self.assertGreater(p_shock, 0.85)

    def test_drawdown_recovery_budget_asymmetric_throttle(self):
        b_ok = compute_drawdown_recovery_budget(0.02, 0.005, max_hard_dd_pct=0.05)
        self.assertGreater(b_ok.capital_throttle_scale, 0.15)
        self.assertAlmostEqual(b_ok.required_recovery_gain_pct, 0.02 / 0.98, places=4)

        b_breach = compute_drawdown_recovery_budget(0.05, 0.005, max_hard_dd_pct=0.05)
        self.assertEqual(b_breach.capital_throttle_scale, 0.0)

    def test_rolling_hurst_distinguishes_trend_from_mean_reversion(self):
        h_trend = RollingHurstEstimator(window=24)
        px = 100.0
        for _ in range(24):
            px *= 1.01
            val_t = h_trend.update(px)
        self.assertGreater(val_t, 0.65)

        h_rev = RollingHurstEstimator(window=24)
        for i in range(24):
            val_r = h_rev.update(100.0 + (1.0 if i % 2 == 0 else -1.0))
        self.assertLess(val_r, 0.45)

    def test_cost_aware_scheduler_defers_spread_spike_but_allows_hedge(self):
        defer = evaluate_execution_timing(current_spread_bps=8.0, median_spread_bps=2.0, is_risk_hedge=False)
        self.assertFalse(defer.dispatch_now)
        hedge = evaluate_execution_timing(current_spread_bps=8.0, median_spread_bps=2.0, is_risk_hedge=True)
        self.assertTrue(hedge.dispatch_now)

if __name__ == "__main__":
    unittest.main()
