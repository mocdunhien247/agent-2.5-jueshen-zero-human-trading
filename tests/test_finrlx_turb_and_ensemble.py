import unittest
from src.risk.turbulence_index_guard import evaluate_finrl_turbulence_index
from src.ai_policy.ensemble_agent_selector import select_finrl_ensemble_leader

class TestFinRlXTurbAndEnsemble(unittest.TestCase):
    def test_turbulence_index_blocks_multivariate_market_panic(self):
        panic = evaluate_finrl_turbulence_index([-3.5, -3.2, -3.8, -3.1], panic_threshold=9.0)
        self.assertFalse(panic.approved)
        self.assertEqual(panic.regime_action, 'LIQUIDATE_OR_HEDGE')
        calm = evaluate_finrl_turbulence_index([0.4, -0.5, 0.3, 0.2])
        self.assertTrue(calm.approved)

    def test_ensemble_selector_picks_highest_sharpe_and_blocks_degraded_pool(self):
        win = select_finrl_ensemble_leader({'PPO': 0.85, 'SAC': 1.42, 'TD3': -0.20})
        self.assertTrue(win.approved)
        self.assertEqual(win.selected_agent, 'SAC')
        bad = select_finrl_ensemble_leader({'PPO': -0.40, 'SAC': -0.15, 'TD3': 0.05})
        self.assertFalse(bad.approved)
        self.assertIn('ALL_ENSEMBLE_AGENTS_DEGRADED', bad.reason)

if __name__ == '__main__':
    unittest.main()
