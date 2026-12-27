import unittest
from src.risk.thesis_invalidation_guard import evaluate_thesis_invalidation_and_action

class TestThesisInvalidationGuard(unittest.TestCase):
    def test_blocks_missing_triggers_and_forbids_averaging_down_in_exit_only(self):
        # 1. No invalidation triggers -> cannot open position
        no_trig = evaluate_thesis_invalidation_and_action('OPEN_LONG', False, 100.0, 95.0, 1.5, 3.0)
        self.assertFalse(no_trig.allowed)
        self.assertIn('MISSING_THESIS_INVALIDATION_TRIGGERS_BLOCK', no_trig.reason)

        # 2. Price breaches stop -> locks THESIS_INVALIDATED_EXIT_ONLY; ADD_SIZE / averaging down blocked
        add_blocked = evaluate_thesis_invalidation_and_action('ADD_SIZE', True, 94.0, 95.0, 1.5, 3.0)
        self.assertFalse(add_blocked.allowed)
        self.assertEqual(add_blocked.status, 'THESIS_INVALIDATED_EXIT_ONLY')
        self.assertFalse(add_blocked.live_execution)
        self.assertEqual(len(add_blocked.forensic_event_hash), 64)

        # 3. REDUCE_ONLY / CLOSE is permitted to unwind risk cleanly
        exit_ok = evaluate_thesis_invalidation_and_action('REDUCE_ONLY', True, 94.0, 95.0, 1.5, 3.0)
        self.assertTrue(exit_ok.allowed)
        self.assertEqual(exit_ok.status, 'THESIS_INVALIDATED_EXIT_ONLY')

if __name__ == '__main__':
    unittest.main()
