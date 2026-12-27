import unittest
from src.safety_gate.alpha_fitness_guard import evaluate_worldquant_alpha_fitness

class TestAlphaFitnessGuard(unittest.TestCase):
    def test_blocks_excessive_turnover_and_sub_universe_fragility(self):
        churn = evaluate_worldquant_alpha_fitness(1.80, daily_turnover_pct=85.0, sub_universe_sharpe=1.20)
        self.assertFalse(churn.approved)
        self.assertIn('TURNOVER_OUT_OF_BOUNDS', churn.reason)

        fragile = evaluate_worldquant_alpha_fitness(1.60, daily_turnover_pct=25.0, sub_universe_sharpe=0.45)
        self.assertFalse(fragile.approved)
        self.assertIn('SUB_UNIVERSE_FRAGILITY_BLOCK', fragile.reason)

        cert = evaluate_worldquant_alpha_fitness(1.75, daily_turnover_pct=22.0, sub_universe_sharpe=1.35)
        self.assertTrue(cert.approved)
        self.assertEqual(cert.execution_mode, 'PAPER_ONLY')
        self.assertGreater(cert.fitness_score, 1.5)

if __name__ == '__main__':
    unittest.main()
