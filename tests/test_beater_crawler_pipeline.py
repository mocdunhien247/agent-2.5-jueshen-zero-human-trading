import unittest
from src.market_physics.beater_crawler_pipeline import BeaterCrawlerScheduler

class TestBeaterCrawlerPipeline(unittest.TestCase):
    def test_beater_scheduler_and_parallel_crawler_broker_flow(self):
        sched = BeaterCrawlerScheduler()
        sched.schedule_beater_task("VN_MACRO_01", "https://vietstock.vn", interval_sec=60, now_ms=1000.0)
        task_env = sched.broker.consume_latest("BEATER.TASK.VN_MACRO_01", max_age_ms=5000.0, now_ms=2000.0)
        self.assertIsNotNone(task_env)
        self.assertEqual(task_env.payload["job_id"], "VN_MACRO_01")

        res = sched.dispatch_crawler_worker(
            worker_id="Bot_1",
            symbol="FPT",
            fetch_fn=lambda sym: {"pe_ratio": 21.4, "roe_pct": 26.8},
            now_ms=2500.0,
        )
        self.assertEqual(res["worker_id"], "Bot_1")
        consumed = sched.broker.consume_latest("CRAWLER.DATA.FPT", max_age_ms=5000.0, now_ms=3000.0)
        self.assertIsNotNone(consumed)
        self.assertEqual(consumed.payload["data"]["pe_ratio"], 21.4)

    def test_raw_tick_to_model_feature_pipeline_and_fail_closed(self):
        sched = BeaterCrawlerScheduler()
        feat = sched.transform_raw_tick_to_model_features(
            "VNM|74900|65100|70000|72450|850000", feed_age_ms=30.0, now_ms=4000.0
        )
        self.assertTrue(feat.is_ready_for_strategy)
        self.assertEqual(feat.symbol, "VNM")
        self.assertEqual(feat.price_change_from_ref_pct, 3.5)

        bad_feat = sched.transform_raw_tick_to_model_features(
            "VNM|74900|65100|70000|79000|850000", feed_age_ms=30.0, now_ms=4100.0
        )
        self.assertFalse(bad_feat.is_ready_for_strategy)
        self.assertIn("HOSE_BAND_BREACH", bad_feat.reason)

if __name__ == "__main__":
    unittest.main()
