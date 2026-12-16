import unittest
from collections import Counter
from pathlib import Path
from streamlit.testing.v1 import AppTest

from src.market_physics.board_feed import get_board_rows

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _group_of(sym: str) -> str:
    u = (sym or "").upper()
    if u.endswith(".VN"):
        return "Việt Nam (.VN)"
    if any(u.endswith(suf) for suf in (".T", ".KS", ".KQ", ".HK", ".SS", ".SZ")):
        return "Châu Á (JP/KR/HK)"
    if any(u.endswith(q) for q in ("USDT", "USDC", "BUSD", "FDUSD", "BTC", "ETH")) or "-USD" in u:
        return "Crypto (24/7)"
    return "Mỹ (US)"


class TestMultiMarketBoard(unittest.TestCase):
    def test_all_four_market_groups_present(self):
        rows = get_board_rows()
        self.assertGreaterEqual(len(rows), 21)
        counts = Counter(_group_of(r.symbol) for r in rows)
        for grp in ("Việt Nam (.VN)", "Mỹ (US)", "Châu Á (JP/KR/HK)", "Crypto (24/7)"):
            self.assertGreater(counts[grp], 0, f"Missing symbols for group: {grp}")

    def test_ui_market_radio_switch_once(self):
        at = AppTest.from_file(APP_PATH, default_timeout=20)
        at.run(timeout=20)
        self.assertEqual(len(at.exception), 0, f"Initial UI error: {at.exception}")
        for r in at.radio:
            if "Thị trường" in (r.label or ""):
                r.set_value("Châu Á (JP/KR/HK)")
                at.run(timeout=20)
                self.assertEqual(len(at.exception), 0, f"Asia switch error: {at.exception}")
                break


if __name__ == "__main__":
    unittest.main()

    def test_state_and_imbalance_classification_across_board(self):
        rows = get_board_rows()
        self.assertEqual(len(rows), 21)
        valid_states = {"TRẦN", "SÀN", "TĂNG", "GIẢM", "TC"}
        for r in rows:
            if r.ceiling > 0 and r.match_price >= r.ceiling:
                st = "TRẦN"
            elif r.floor > 0 and r.match_price <= r.floor:
                st = "SÀN"
            elif r.match_price > r.tc:
                st = "TĂNG"
            elif r.match_price < r.tc:
                st = "GIẢM"
            else:
                st = "TC"
            self.assertIn(st, valid_states)
            imb = round(r.bid_ask_imbalance() * 100.0, 2)
            self.assertGreaterEqual(imb, -100.0)
            self.assertLessEqual(imb, 100.0)

    def test_counterfactual_replay_multi_market_summary_and_diffs(self):
        from src.audit.forensic_logger import ForensicAuditLogger
        from src.replay.counterfactual_engine import replay_forensic_history

        empty_res = replay_forensic_history([])
        self.assertEqual(empty_res["total_blocks_replayed"], 0)
        self.assertEqual(empty_res["diverged_decisions"], 0)
        self.assertEqual(empty_res["diffs"], [])

        logger = ForensicAuditLogger()
        for idx, (sym, venue, px, ood, spoof, uq, auc) in enumerate(
            [
                ("FPT.VN", "HOSE_VN30", 125.0, 0.15, 0.10, 0.08, False),
                ("7203.T", "TSE_ASIA", 2850.0, 0.75, 0.20, 0.12, False),
                ("BTCUSDT", "BINANCE_CRYPTO", 96500.0, 0.25, 0.70, 0.10, False),
            ],
            start=1,
        ):
            logger.record_decision(
                cycle_id=idx,
                symbol=sym,
                venue=venue,
                action="BUY",
                proposed_size_usd=1000.0,
                final_size_usd=1000.0,
                status="APPROVED",
                reason="OK",
                telemetry={
                    "ood_score": ood,
                    "spoof_score": spoof,
                    "uq_uncertainty": uq,
                    "is_periodic_auction": auc,
                    "reference_price": px,
                },
            )

        import json
        records = json.loads(logger.export_json())
        res = replay_forensic_history(records, tau_ood=0.55, tau_spoof=0.50, max_allowed_uq=0.25, block_periodic_auctions=True)
        self.assertEqual(res["total_blocks_replayed"], 3)
        self.assertEqual(len(res["diffs"]), 3)
        self.assertEqual(res["diverged_decisions"], 2)
        self.assertAlmostEqual(res["original_approved_usd"], 3000.0)
        self.assertAlmostEqual(res["replayed_approved_usd"], 1000.0)
        self.assertAlmostEqual(res["capital_delta_usd"], -2000.0)
        self.assertIn("by_venue", res)
        self.assertEqual(set(res["by_venue"].keys()), {"HOSE_VN30", "TSE_ASIA", "BINANCE_CRYPTO"})
        self.assertEqual(res["by_venue"]["TSE_ASIA"]["diverged"], 1)
        us_res = replay_forensic_history(
            [
                {
                    "record_index": 99,
                    "timestamp_utc": "2026-12-16T09:00:00Z",
                    "venue": "NYSE_NASDAQ",
                    "telemetry": {"ood_score": 0.10, "spoofing_ratio": 0.05},
                    "ai_proposal": {"action": "BUY", "size_usd": 500.0, "uncertainty_uq": 0.05},
                    "executed_decision": {"status": "APPROVED", "final_size_usd": 500.0, "reason": "OK"},
                }
            ],
            tau_ood=0.55,
            tau_spoof=0.50,
            max_allowed_uq=0.25,
        )
        self.assertEqual(us_res["total_blocks_replayed"], 1)

        from src.audit.forensic_logger import ForensicAuditLogger, verify_forensic_chain

        audit_logger = ForensicAuditLogger()
        for idx, (sym, venue, px) in enumerate(
            [
                ("FPT.VN", "HOSE_VN30", 125.0),
                ("AAPL", "NYSE_NASDAQ", 245.0),
                ("7203.T", "ASIA_JP_KR_HK", 2850.0),
                ("BTCUSDT", "BINANCE_CRYPTO", 96500.0),
            ],
            start=1,
        ):
            audit_logger.record_decision(
                cycle_id=idx,
                symbol=sym,
                venue=venue,
                action="BUY",
                proposed_size_usd=1000.0,
                final_size_usd=1000.0,
                status="APPROVED",
                reason="OK",
                telemetry={"reference_price": px},
            )
        chain_records = json.loads(audit_logger.export_json())
        ok_chain, _ = verify_forensic_chain(chain_records)
        self.assertTrue(ok_chain)
        self.assertEqual(len(chain_records), 4)

        from src.execution.smart_order_router import SmartOrderRouter
        from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState

        sor = SmartOrderRouter()
        none_plan = sor.plan_execution(0.0, 100_000.0, 5.0)
        self.assertEqual(none_plan.strategy, "NONE")
        self.assertEqual(none_plan.slices, 0)

        active_plan = sor.plan_execution(25_000.0, 250_000.0, 5.0)
        self.assertGreaterEqual(active_plan.slices, 1)
        self.assertGreater(active_plan.slice_size_usd, 0.0)

        guard = ContagionGuard()
        state = PortfolioRiskState(
            active_positions_count=4,
            cross_asset_correlation=0.35,
            total_portfolio_drawdown=0.01,
            gross_exposure_ratio=0.40,
        )
        self.assertLess(state.cross_asset_correlation, guard.max_correlation_threshold)
        self.assertLess(state.total_portfolio_drawdown, guard.portfolio_dd_limit)
        self.assertLess(state.gross_exposure_ratio, guard.max_gross_exposure)

        from src.ai_policy.constrained_agent import AIProposal, ConstrainedJueshenAgent
        from src.safety_gate.pre_action_verifier import MarketTelemetry, PreActionGate

        gate = PreActionGate()
        env = gate.verify_and_bound(
            MarketTelemetry(0.15, 0.10, 500_000.0, 0.05, 0.05, 0.25, 0.01),
            VN30_SPEC,
        )
        agent = ConstrainedJueshenAgent(max_allowed_uq=0.35)
        bad_prop = AIProposal("BUY", -500.0, 0.10)
        bad_dec = agent.execute_within_envelope(bad_prop, env)
        self.assertEqual(bad_dec.final_action, "HOLD")
        self.assertEqual(bad_dec.final_size_usd, 0.0)

        high_uq_prop = AIProposal("BUY", 5_000.0, 0.90)
        high_uq_dec = agent.execute_within_envelope(high_uq_prop, env)
        self.assertEqual(high_uq_dec.status, "BLOCKED_UNCERTAINTY")
        self.assertEqual(high_uq_dec.final_action, "HOLD")

        from src.ledger.portfolio_ledger import PortfolioLedger

        ledger = PortfolioLedger(initial_cash_usd=50_000.0)
        bought_usd = ledger.apply_fill("FPT.VN", "BUY", 10_000.0, 100.0, fee_bps=10.0)
        self.assertGreater(bought_usd, 0.0)
        self.assertIn("FPT.VN", ledger.positions)
        sold_usd = ledger.apply_fill("FPT.VN", "SELL", 999_999.0, 110.0, fee_bps=10.0)
        self.assertGreater(sold_usd, 0.0)
        self.assertEqual(ledger.positions["FPT.VN"].quantity, 0.0)
        self.assertEqual(ledger.positions["FPT.VN"].avg_entry_price, 0.0)
        eq = ledger.get_equity_summary({"FPT.VN": 110.0})
        self.assertAlmostEqual(eq["total_equity_usd"], eq["cash_usd"], places=2)

    def test_ui_time_travel_replay_controls_render_cleanly(self):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file("app.py", default_timeout=20.0)
        at.run()
        self.assertFalse(at.exception)
        if at.slider:
            at.slider[0].set_value(0.60)
            at.run()
            self.assertFalse(at.exception)
        if at.checkbox:
            at.checkbox[0].check()
            at.run()
            self.assertFalse(at.exception)

    def test_ui_stress_and_benchmark_controls_render_cleanly(self):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file("app.py", default_timeout=20.0)
        at.run()
        self.assertFalse(at.exception)
        if at.selectbox:
            opts = at.selectbox[0].options
            if len(opts) > 1:
                at.selectbox[0].set_value(opts[1])
                at.run()
                self.assertFalse(at.exception)
        if at.number_input:
            at.number_input[0].set_value(at.number_input[0].value)
            at.run()
            self.assertFalse(at.exception)
