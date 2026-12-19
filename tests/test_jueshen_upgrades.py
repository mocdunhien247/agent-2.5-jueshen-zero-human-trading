import hashlib
import json
import unittest

from src.audit.chain_verifier import verify_forensic_chain
from src.audit.forensic_logger import _sanitize_for_json
from src.market_physics.failover_cache import FailoverTTLCache
from src.risk.volatility_sizer import DynamicVolatilitySizer


class TestJueshenUpgrades(unittest.TestCase):
    def test_dynamic_volatility_sizer_scales_down_in_high_vol(self):
        sizer = DynamicVolatilitySizer(max_risk_per_trade=0.01, target_atr_pct=0.02, kelly_multiplier=0.25)
        calm = sizer.compute_size(equity_usd=100_000.0, atr_pct=0.015, win_prob=0.58, payoff_ratio=1.6)
        storm = sizer.compute_size(equity_usd=100_000.0, atr_pct=0.06, win_prob=0.58, payoff_ratio=1.6)
        neg = sizer.compute_size(equity_usd=100_000.0, atr_pct=0.02, win_prob=0.30, payoff_ratio=1.0)
        self.assertGreater(calm.approved_usd, storm.approved_usd)
        self.assertGreater(storm.approved_usd, 0.0)
        self.assertEqual(neg.approved_usd, 0.0)
        self.assertEqual(neg.reason, "NEGATIVE_EDGE_ZERO_SIZE")

    def test_failover_cache_falls_back_and_caches(self):
        cache = FailoverTTLCache(ttl_seconds=10.0)
        calls = {"primary": 0, "backup": 0}

        def primary(_sym):
            calls["primary"] += 1
            raise TimeoutError("rate limit")

        def backup(_sym):
            calls["backup"] += 1
            return {"price": 95_000.0}

        src1, val1 = cache.fetch_with_failover("BTCUSDT", [("PRIMARY", primary), ("BACKUP", backup)], now_ts=100.0)
        src2, val2 = cache.fetch_with_failover("BTCUSDT", [("PRIMARY", primary), ("BACKUP", backup)], now_ts=105.0)
        self.assertEqual(src1, "BACKUP")
        self.assertEqual(src2, "CACHE:BACKUP")
        self.assertEqual(val1, val2)
        self.assertEqual(calls["primary"], 1)
        self.assertEqual(calls["backup"], 1)

    def test_verify_forensic_chain_detects_tamper_and_index_gap(self):
        prev = "GENESIS_BLOCK_JUSHEN_V4"
        body = _sanitize_for_json({
            "record_index": 0,
            "timestamp_utc": "2026-12-19T00:00:00Z",
            "event_type": "CYCLE",
            "venue": "GLOBAL",
            "telemetry": {"price": 100.0},
            "safe_envelope": {"max_cap": 1000.0},
            "ai_proposal": {"action": "HOLD"},
            "executed_decision": {"action": "HOLD"},
        })
        raw = json.dumps({"prev": prev, "payload": body}, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        rec = dict(body, prev_hash_sha256=prev, record_hash_sha256=digest)

        ok, msg = verify_forensic_chain([rec])
        self.assertTrue(ok, msg)

        tampered = dict(rec, telemetry={"price": 999.0})
        ok_t, msg_t = verify_forensic_chain([tampered])
        self.assertFalse(ok_t)
        self.assertIn("TAMPER_DETECTED_AT_INDEX_0", msg_t)

        gapped = dict(rec, record_index=2)
        ok_g, msg_g = verify_forensic_chain([gapped])
        self.assertFalse(ok_g)
        self.assertIn("INDEX_DISCONTINUITY_AT_0", msg_g)


if __name__ == "__main__":
    unittest.main()

    def test_daily_drawdown_and_sector_guard(self):
        from src.safety_gate.pre_action_verifier import SafeActionEnvelope
        from src.safety_gate.sector_drawdown_guard import DailyDrawdownAndSectorGuard, SectorDrawdownState

        guard = DailyDrawdownAndSectorGuard(max_daily_dd_pct=0.03, max_sector_allocation_pct=0.35)
        base_env = SafeActionEnvelope(
            allowed_actions=["BUY", "SELL", "HOLD"],
            max_position_usd=50_000.0,
            lock_reason="NONE",
            latency_ms=0.01,
        )

        # 1. Cắt giảm trần lệnh khi nhóm ngành VN_BANKING đã chiếm 25,000 / 100,000 (còn dư 10,000 tới ngưỡng 35%)
        state_sector = SectorDrawdownState(
            session_start_equity_usd=100_000.0,
            current_equity_usd=100_000.0,
            sector_exposures_usd={"VN_BANKING": 25_000.0},
        )
        res_sector = guard.enforce_bounds(base_env, "VCB.VN", state_sector)
        self.assertEqual(res_sector.max_position_usd, 10_000.0)
        self.assertEqual(res_sector.lock_reason, "SECTOR_THROTTLED_VN_BANKING")

        # 2. Khóa cứng khi sụt giảm trong ngày chạm 3.5% (> 3.0%)
        state_dd = SectorDrawdownState(
            session_start_equity_usd=100_000.0,
            current_equity_usd=96_500.0,
            sector_exposures_usd={},
        )
        res_dd = guard.enforce_bounds(base_env, "BTCUSDT", state_dd)
        self.assertEqual(res_dd.max_position_usd, 0.0)
        self.assertIn("DAILY_MAXDD_LOCK", res_dd.lock_reason)
        self.assertEqual(res_dd.allowed_actions, ["HOLD", "REDUCE_ONLY"])
