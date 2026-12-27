import unittest
from src.safety_gate.sentiment_shock_gate import evaluate_external_finllm_sentiment

class TestSentimentShockGate(unittest.TestCase):
    def test_corroborated_panic_news_blocks_new_longs_and_escalates_s2(self):
        v = evaluate_external_finllm_sentiment(-0.85, confidence=0.90, news_age_sec=15.0, corroborating_sources=3)
        self.assertFalse(v.allow_new_longs)
        self.assertEqual(v.position_scale, 0.0)
        self.assertEqual(v.escalated_regime_hint, "S2")

    def test_uncorroborated_or_corrupt_signal_handled_safely(self):
        corrupt = evaluate_external_finllm_sentiment(None, 0.9, 10.0)
        self.assertFalse(corrupt.allow_new_longs)
        self.assertEqual(corrupt.escalated_regime_hint, "S3")

        fomo = evaluate_external_finllm_sentiment(0.95, confidence=0.95, news_age_sec=5.0, corroborating_sources=2)
        self.assertTrue(fomo.allow_new_longs)
        self.assertLess(fomo.position_scale, 1.0)

if __name__ == "__main__":
    unittest.main()
