import unittest
from src.risk.alpha_orthogonality_guard import evaluate_alpha_self_correlation

class TestAlphaOrthogonalityGuard(unittest.TestCase):
    def test_blocks_redundant_alpha_above_70pct_self_correlation(self):
        crowded = evaluate_alpha_self_correlation({'ALPHA_01': 0.42, 'ALPHA_02': 0.78})
        self.assertFalse(crowded.approved)
        self.assertEqual(crowded.most_correlated_peer, 'ALPHA_02')
        self.assertIn('SELF_CORRELATION_CROWDING_BLOCK', crowded.reason)

        clean = evaluate_alpha_self_correlation({'ALPHA_01': 0.35, 'ALPHA_02': -0.52})
        self.assertTrue(clean.approved)

if __name__ == '__main__':
    unittest.main()
