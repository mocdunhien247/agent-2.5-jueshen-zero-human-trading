import unittest
from src.audit.ml_training_hygiene_guard import verify_ml_training_and_signal_hygiene

class TestMlTrainingHygieneGuard(unittest.TestCase):
    def test_blocks_shuffle_leakage_raw_prices_and_low_probability_trades(self):
        shuf = verify_ml_training_and_signal_hygiene(True, 100.0, 200.0, False, 0.75)
        self.assertFalse(shuf.approved)
        self.assertIn('SHUFFLE_SPLIT_DATA_LEAKAGE_BLOCK', shuf.reason)
        raw = verify_ml_training_and_signal_hygiene(False, 100.0, 200.0, True, 0.75)
        self.assertFalse(raw.approved)
        self.assertIn('RAW_PRICE_NON_STATIONARY_FEATURE_BLOCK', raw.reason)
        low_p = verify_ml_training_and_signal_hygiene(False, 100.0, 200.0, False, 0.51)
        self.assertFalse(low_p.approved)
        self.assertIn('LOW_PROBA_NOISE_TRADE_BLOCK', low_p.reason)

    def test_approves_chronological_pct_change_model_above_threshold(self):
        ok = verify_ml_training_and_signal_hygiene(False, 100.0, 200.0, False, 0.68)
        self.assertTrue(ok.approved)

if __name__ == '__main__':
    unittest.main()
