import json
import unittest

from src.market_physics.board_feed import ElectronicBoardRow, PriceLevel, get_board_row, get_board_rows
from src.reporting.session_report import SessionReporter
from src.safety_gate.circuit_breaker import SystemCircuitBreaker


class TestBoardFeedAndCircuitBreaker(unittest.TestCase):
    def test_sample_board_row_and_imbalance(self):
        row = get_board_row("ACB")
        self.assertIsNotNone(row)
        self.assertEqual(row.exchange, "HOSE")
        self.assertGreater(row.ceiling, row.tc)
        self.assertLess(row.floor, row.tc)
        imb = row.bid_ask_imbalance()
        self.assertAlmostEqual(imb, 0.0822, places=4)

    def test_expanded_symbols_and_aliases(self):
        all_rows = get_board_rows()
        self.assertGreaterEqual(len(all_rows), 15)
        for sym in ["MBB.VN", "FPT.VN", "HPG.VN", "VIC.VN", "VCB.VN", "VNM.VN", "MWG.VN", "VIX.VN", "BTCUSDT", "ETHUSDT", "SPY", "QQQ"]:
            row = get_board_row(sym)
            self.assertIsNotNone(row, f"Missing board row for {sym}")
            self.assertGreater(row.ceiling, row.tc)
            self.assertLess(row.floor, row.tc)
        # Kiểm tra tra cứu khớp cả khi bỏ .VN
        mbb_alias = get_board_row("MBB")
        self.assertIsNotNone(mbb_alias)
        self.assertEqual(mbb_alias.symbol, "MBB.VN")

    def test_ceiling_and_floor_distances(self):
        row = ElectronicBoardRow(
            symbol="TEST.VN",
            exchange="HOSE",
            tc=100.0,
            ceiling=107.0,
            floor=93.0,
            bids=[PriceLevel(107.0, 50.0), PriceLevel(106.0, 30.0), PriceLevel(105.0, 20.0)],
            asks=[PriceLevel(107.0, 10.0), PriceLevel(108.0, 10.0), PriceLevel(109.0, 10.0)],
            match_price=107.0,
            match_vol=15.0,
            change=7.0,
            pct_change=7.0,
            total_vol=2000.0,
            high=107.0,
            low=100.0,
            avg_price=105.5,
        )
        self.assertAlmostEqual(row.dist_to_ceiling_pct(), 0.0, places=4)
        self.assertGreater(row.dist_to_floor_pct(), 12.0)

        floor_row = ElectronicBoardRow(
            symbol="FLR.VN",
            exchange="HOSE",
            tc=100.0,
            ceiling=107.0,
            floor=93.0,
            bids=[PriceLevel(93.0, 10.0), PriceLevel(92.0, 10.0), PriceLevel(91.0, 10.0)],
            asks=[PriceLevel(93.0, 80.0), PriceLevel(94.0, 60.0), PriceLevel(95.0, 50.0)],
            match_price=93.0,
            match_vol=20.0,
            change=-7.0,
            pct_change=-7.0,
            total_vol=2500.0,
            high=100.0,
            low=93.0,
            avg_price=94.5,
        )
        self.assertAlmostEqual(floor_row.dist_to_floor_pct(), 0.0, places=4)
        self.assertLess(floor_row.bid_ask_imbalance(), -0.5)

    def test_telemetry_and_breakout_mapping(self):
        row = get_board_row("MBB.VN")
        self.assertIsNotNone(row)
        tele = row.to_telemetry()
        signals = row.to_breakout_signals()
        self.assertGreater(tele.effective_depth_usd, 0.0)
        self.assertAlmostEqual(signals.breakout_move_pct, 0.0041, places=5)
        self.assertEqual(signals.session_phase, "CONTINUOUS")

    def test_circuit_breaker_trips_on_consecutive_blocks_and_budget(self):
        breaker = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=50_000.0)
        s1 = breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        s2 = breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        self.assertFalse(s1.tripped)
        self.assertFalse(s2.tripped)
        self.assertEqual(s2.consecutive_blocks, 2)

        s_ok = breaker.record_outcome("APPROVED", 10_000.0)
        self.assertFalse(s_ok.tripped)
        self.assertEqual(s_ok.consecutive_blocks, 0)
        self.assertAlmostEqual(s_ok.cumulative_allocated_usd, 10_000.0)

        breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        s3 = breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        self.assertTrue(s3.tripped)
        self.assertEqual(s3.consecutive_blocks, 3)
        self.assertIn("TOXIC_STREAK_HALT(3_CONSECUTIVE_BLOCKS)", s3.trip_reason)

        budget_breaker = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=20_000.0)
        sb = budget_breaker.record_outcome("APPROVED", 25_000.0)
        self.assertTrue(sb.tripped)
        self.assertIn("SESSION_BUDGET_CAP_BREACH", sb.trip_reason)

    def test_session_reporter_summary_and_exports(self):
        reporter = SessionReporter()
        reporter.add_record(
            cycle_index=1,
            symbol="MBB.VN",
            exchange="HOSE",
            match_price=24.3,
            bid_ask_imbalance=0.18,
            dist_to_ceiling_pct=6.54,
            dist_to_floor_pct=7.37,
            trap_is_false_breakout=False,
            trap_score=0.12,
            breaker_tripped=False,
            breaker_reason="NOMINAL",
            decision_status="APPROVED",
            executed_usd=5000.0,
        )
        reporter.add_record(
            cycle_index=2,
            symbol="HPG.VN",
            exchange="HOSE",
            match_price=26.7,
            bid_ask_imbalance=-0.11,
            dist_to_ceiling_pct=7.38,
            dist_to_floor_pct=6.63,
            trap_is_false_breakout=True,
            trap_score=0.78,
            breaker_tripped=True,
            breaker_reason="TOXIC_STREAK_HALT(3_CONSECUTIVE_BLOCKS)",
            decision_status="BLOCKED_PRE_ACTION",
            executed_usd=0.0,
        )
        summary = reporter.summary()
        self.assertEqual(summary["total_cycles"], 2)
        self.assertEqual(summary["false_breakout_cycles"], 1)
        self.assertEqual(summary["breaker_tripped_cycles"], 1)
        self.assertAlmostEqual(summary["total_executed_usd"], 5000.0)

        parsed = json.loads(reporter.to_json())
        self.assertEqual(parsed["summary"]["total_cycles"], 2)
        csv_text = reporter.to_csv()
        self.assertIn("MBB.VN", csv_text)
        self.assertIn("TOXIC_STREAK_HALT(3_CONSECUTIVE_BLOCKS)", csv_text)

    def test_session_reporter_enriched_summary_keys(self):
        from src.reporting.session_report import SessionReporter
        rep = SessionReporter()
        rep.add_record(
            cycle_index=1, symbol="BTCUSDT", exchange="GLOBAL", match_price=95000.0,
            bid_ask_imbalance=0.2, dist_to_ceiling_pct=3.0, dist_to_floor_pct=4.0,
            trap_is_false_breakout=True, trap_score=0.7, breaker_tripped=False,
            breaker_reason="", decision_status="APPROVED", executed_usd=250.0,
        )
        rep.add_record(
            cycle_index=2, symbol="FPT.VN", exchange="HOSE", match_price=120.0,
            bid_ask_imbalance=-0.1, dist_to_ceiling_pct=2.0, dist_to_floor_pct=5.0,
            trap_is_false_breakout=False, trap_score=0.1, breaker_tripped=True,
            breaker_reason="MAX_BLOCKS", decision_status="BLOCKED", executed_usd=0.0,
        )
        sm = rep.summary()
        self.assertEqual(sm["cycles"], 2)
        self.assertEqual(sm["false_breakout_count"], 1)
        self.assertEqual(sm["breaker_trip_count"], 1)
        self.assertEqual(sm["total_executed_usd"], 250.0)
        self.assertAlmostEqual(sm["avg_imbalance"], 0.05, places=4)

    def test_hose_vn30_dynamic_tick_sizes(self):
        from src.market_physics.market_spec import VN30_SPEC
        self.assertEqual(VN30_SPEC.get_tick_size(8.5), 0.01)
        self.assertEqual(VN30_SPEC.get_tick_size(25.4), 0.05)
        self.assertEqual(VN30_SPEC.get_tick_size(120.0), 0.1)
        self.assertEqual(VN30_SPEC.round_price(25.43), 25.45)
        self.assertEqual(VN30_SPEC.round_price(25.43, mode="floor"), 25.4)
        self.assertEqual(VN30_SPEC.round_price(120.14), 120.1)
        self.assertTrue(VN30_SPEC.is_valid_tick(25.45))
        self.assertFalse(VN30_SPEC.is_valid_tick(25.43))

    def test_safety_gate_blocks_invalid_hose_tick_and_ato_atc(self):
        from src.market_physics.market_spec import VN30_SPEC
        from src.safety_gate.pre_action_verifier import MarketTelemetry, PreActionGate
        gate = PreActionGate()
        bad_tick_tel = MarketTelemetry(0.1, 0.1, 100000.0, 0.05, 0.05, 0.1, 0.01, order_price=25.43, session_phase="CONTINUOUS")
        env_tick = gate.verify_and_bound(bad_tick_tel, VN30_SPEC)
        self.assertEqual(env_tick.lock_reason, "INVALID_HOSE_TICK_SIZE")
        self.assertEqual(env_tick.max_position_usd, 0.0)
        ato_tel = MarketTelemetry(0.1, 0.1, 100000.0, 0.05, 0.05, 0.1, 0.01, order_price=25.45, session_phase="ATO")
        env_ato = gate.verify_and_bound(ato_tel, VN30_SPEC)
        self.assertEqual(env_ato.lock_reason, "HOSE_PERIODIC_AUCTION_LOCK(ATO)")
        atc_tel = MarketTelemetry(0.1, 0.1, 100000.0, 0.05, 0.05, 0.1, 0.01, order_price=25.45, session_phase="ATC")
        env_atc = gate.verify_and_bound(atc_tel, VN30_SPEC)
        self.assertEqual(env_atc.lock_reason, "HOSE_PERIODIC_AUCTION_LOCK(ATC)")
        ok_tel = MarketTelemetry(0.1, 0.1, 100000.0, 0.05, 0.05, 0.1, 0.01, order_price=25.45, session_phase="CONTINUOUS")
        env_ok = gate.verify_and_bound(ok_tel, VN30_SPEC)
        self.assertIn(env_ok.lock_reason, ("NOMINAL_VERIFIED", "COUNCIL_CONSENSUS(90%)"))
        self.assertGreater(env_ok.max_position_usd, 0.0)

    def test_get_hose_session_phase_vietnam_time(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from src.market_physics.board_feed import get_hose_session_phase
        tz = ZoneInfo("Asia/Ho_Chi_Minh")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 16, 8, 45, tzinfo=tz)), "PRE_OPEN")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 16, 9, 10, tzinfo=tz)), "ATO")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 16, 10, 30, tzinfo=tz)), "CONTINUOUS")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 16, 12, 0, tzinfo=tz)), "LUNCH_BREAK")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 16, 13, 30, tzinfo=tz)), "CONTINUOUS")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 16, 14, 35, tzinfo=tz)), "ATC")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 16, 15, 15, tzinfo=tz)), "CLOSED")
        self.assertEqual(get_hose_session_phase(datetime(2026, 12, 19, 10, 0, tzinfo=tz)), "CLOSED")

    def test_sqlite_forensic_persistence_and_crash_recovery(self):
        import json, os, tempfile
        from src.audit.forensic_logger import ForensicAuditLogger
        from src.audit.chain_verifier import verify_forensic_chain
        from src.safety_gate.pre_action_verifier import MarketTelemetry, SafeActionEnvelope
        from src.ai_policy.constrained_agent import AIProposal, ExecutedDecision
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = os.path.join(tmpdir, "audit_test.db")
            logger1 = ForensicAuditLogger(persist_path=db_file)
            tel = MarketTelemetry(0.1, 0.1, 50000.0, 0.05, 0.05, 0.1, 0.01)
            env = SafeActionEnvelope(["BUY", "HOLD"], 10000.0, "NOMINAL_VERIFIED", 0.02)
            prop = AIProposal("BUY", 5000.0, 0.15)
            dec = ExecutedDecision("BUY", 5000.0, "APPROVED", "OK")
            logger1.capture("HOSE_VN30", tel, env, prop, dec)
            logger1.close()
            logger2 = ForensicAuditLogger(persist_path=db_file)
            self.assertEqual(len(logger2.records), 1)
            logger2.capture("HOSE_VN30", tel, env, prop, dec)
            is_valid, msg = verify_forensic_chain(json.loads(logger2.export_json()))
            logger2.close()
            self.assertTrue(is_valid, msg)
            self.assertIn("2 blocks", msg)

    def test_counterfactual_time_travel_replay_from_sqlite_history(self):
        import json, os, tempfile
        from src.audit.forensic_logger import ForensicAuditLogger
        from src.audit.counterfactual_replay import replay_forensic_history
        from src.safety_gate.pre_action_verifier import MarketTelemetry, SafeActionEnvelope
        from src.ai_policy.constrained_agent import AIProposal, ExecutedDecision
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = os.path.join(tmpdir, "history.db")
            logger = ForensicAuditLogger(persist_path=db_file)
            tel = MarketTelemetry(0.60, 0.10, 100000.0, 0.05, 0.05, 0.1, 0.01)
            env = SafeActionEnvelope(["BUY", "HOLD"], 10000.0, "NOMINAL_VERIFIED", 0.01)
            prop = AIProposal("BUY", 5000.0, 0.20)
            dec = ExecutedDecision("BUY", 5000.0, "APPROVED", "OK")
            logger.capture("CRYPTO_PERP", tel, env, prop, dec)
            logger.close()
            reloaded = ForensicAuditLogger(persist_path=db_file)
            res = replay_forensic_history(json.loads(reloaded.export_json()), tau_ood=0.40)
            reloaded.close()
            self.assertEqual(res["total_blocks_replayed"], 1)
            self.assertEqual(res["diverged_decisions"], 1)

    def test_adversarial_shadow_council_veto_and_consensus(self):
        from src.market_physics.market_spec import VN30_SPEC
        from src.safety_gate.pre_action_verifier import MarketTelemetry, PreActionGate
        from src.safety_gate.shadow_council import AdversarialShadowCouncil
        council = AdversarialShadowCouncil()
        trap_tel = MarketTelemetry(0.30, 0.45, 10000.0, 0.04, 0.04, 0.1, 0.01, order_price=25.45, session_phase="CONTINUOUS")
        verdict = council.deliberate(trap_tel, VN30_SPEC)
        self.assertFalse(verdict.approved)
        self.assertEqual(verdict.veto_agent, "LIQUIDITY_PREDATOR")
        self.assertLess(verdict.latency_us, 1000.0)
        gate = PreActionGate()
        env = gate.verify_and_bound(trap_tel, VN30_SPEC)
        self.assertIn("SHADOW_VETO:LIQUIDITY_PREDATOR", env.lock_reason)


if __name__ == "__main__":
    unittest.main()

    def test_session_reporter_enriched_summary_keys(self):
        from src.reporting.session_report import SessionReporter
        rep = SessionReporter()
        rep.add_record(1, "BTCUSDT", "GLOBAL", 95000.0, 0.2, 3.0, 4.0, True, 0.7, False, "", "APPROVED", 250.0)
        rep.add_record(2, "FPT.VN", "HOSE", 120.0, -0.1, 2.0, 5.0, False, 0.1, True, "MAX_BLOCKS", "BLOCKED", 0.0)
        sm = rep.summary()
        self.assertEqual(sm["cycles"], 2)
        self.assertEqual(sm["false_breakout_count"], 1)
        self.assertEqual(sm["breaker_trip_count"], 1)
        self.assertEqual(sm["total_executed_usd"], 250.0)
        self.assertAlmostEqual(sm["avg_imbalance"], 0.05, places=4)
