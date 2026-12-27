import unittest
from src.audit.recursive_stability_guard import verify_recursive_indicator_stability
from src.safety_gate.cooldown_protection_guard import evaluate_pair_cooldown_protection

class TestFreqtradeInspiredGuards(unittest.TestCase):
    def test_recursive_stability_blocks_warmup_dependent_signals(self):
        unstable = verify_recursive_indicator_stability(0.82, 0.45, max_allowed_divergence=0.05)
        self.assertFalse(unstable.stable)
        self.assertIn('RECURSIVE_WARMUP_INSTABILITY_BLOCK', unstable.reason)
        stable = verify_recursive_indicator_stability(0.82, 0.81, max_allowed_divergence=0.05)
        self.assertTrue(stable.stable)

    def test_cooldown_protection_locks_pair_after_consecutive_stoplosses(self):
        locked = evaluate_pair_cooldown_protection(consecutive_stoplosses=3, seconds_since_last_stoploss=120.0)
        self.assertFalse(locked.allowed)
        self.assertIn('STOPLOSS_STREAK_COOLDOWN_LOCK', locked.reason)
        clear = evaluate_pair_cooldown_protection(consecutive_stoplosses=3, seconds_since_last_stoploss=1200.0)
        self.assertTrue(clear.allowed)

if __name__ == '__main__':
    unittest.main()
