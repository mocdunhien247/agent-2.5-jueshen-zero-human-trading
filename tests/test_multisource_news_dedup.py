import unittest
from src.safety_gate.sentiment_shock_gate import NewsSignalItem, evaluate_multisource_news_shock

class TestMultisourceNewsDedup(unittest.TestCase):
    def test_deduplicates_syndicated_social_spam_and_weights_tier1(self):
        now_ms = 1_700_000_000_000.0
        # 3 syndicated Tier-3 Reddit posts with identical headline -> deduplicated to 1 weak signal
        spam = [
            NewsSignalItem("Rumor: bank liquidity issue!", -0.80, 0.80, source_tier=3, event_effective_utc_ms=now_ms - 5000.0)
            for _ in range(3)
        ]
        res_spam = evaluate_multisource_news_shock(spam, decision_utc_ms=now_ms)
        self.assertEqual(res_spam.unique_corroborating_sources, 1)
        self.assertTrue(res_spam.allow_new_longs)

        # Single verified Tier-1 Bloomberg/Exchange shock -> immediately locks S2
        tier1 = [
            NewsSignalItem("Central Bank Emergency Rate Hike 200bps", -0.90, 0.95, source_tier=1, event_effective_utc_ms=now_ms - 2000.0)
        ]
        res_t1 = evaluate_multisource_news_shock(tier1, decision_utc_ms=now_ms)
        self.assertFalse(res_t1.allow_new_longs)
        self.assertEqual(res_t1.escalated_regime_hint, "S2")

    def test_blocks_future_trading_date_anchor_leakage(self):
        now_ms = 1_700_000_000_000.0
        leaked = [
            NewsSignalItem("Next-day NYSE open anchored headline", -0.50, 0.90, source_tier=1, event_effective_utc_ms=now_ms + 60_000.0)
        ]
        res = evaluate_multisource_news_shock(leaked, decision_utc_ms=now_ms)
        self.assertFalse(res.allow_new_longs)
        self.assertIn("FUTURE_ANCHORED_NEWS_LEAK", res.reason)

if __name__ == "__main__":
    unittest.main()
