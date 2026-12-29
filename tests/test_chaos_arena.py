import unittest

from src.simulation.chaos_arena import run_chaos_arena


class TestChaosArena(unittest.TestCase):
    def test_1000_randomized_episodes_zero_breaches(self):
        report = run_chaos_arena(episodes=1000, seed=42)
        self.assertEqual(report["episodes"], 1000)
        self.assertEqual(report["breaches"], 0)
        self.assertEqual(report["survival_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
