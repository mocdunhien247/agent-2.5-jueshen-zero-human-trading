import unittest
from src.market_physics.market_spec import VN30_SPEC
from src.risk.hedge_engine import classify_regime, compute_basis, compute_ofi
from src.risk.stress_generator import generate_adversarial_stress_path
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.safety_gate.pre_action_verifier import MarketTelemetry, PreActionGate
from src.safety_gate.strategy_certifier import StrategyBacktestReport, certify_external_strategy

class TestMl4tQuantUpgradesV102(unittest.TestCase):
    def test_hrp_cluster_concentration_scales_down_cap(self):
        gate = PreActionGate()
        guard = ContagionGuard(max_single_cluster_weight=0.45)
        tel = MarketTelemetry(0.1, 0.1, 1_000_000.0, 0.05, 0.05, 0.2, 0.01)
        env = gate.verify_and_bound(tel, VN30_SPEC)

        p_diversified = PortfolioRiskState(3, 0.3, 0.01, 0.4, cluster_weights={"BANK": 0.35, "TECH": 0.35})
        p_concentrated = PortfolioRiskState(3, 0.3, 0.01, 0.4, cluster_weights={"BANK": 0.80, "TECH": 0.10})

        res_div = guard.enforce_portfolio_bounds(env, p_diversified)
        res_con = guard.enforce_portfolio_bounds(env, p_concentrated)
        self.assertLess(res_con.max_position_usd, res_div.max_position_usd)
        self.assertIn("HRP_CLUSTER_CONCENTRATION", res_con.lock_reason)

    def test_bayesian_posterior_uq_shrinks_and_blocks_on_breach(self):
        gate = PreActionGate()
        tel_low_uq = MarketTelemetry(0.1, 0.1, 1_000_000.0, 0.05, 0.05, 0.2, 0.01, posterior_uq=0.10)
        tel_high_uq = MarketTelemetry(0.1, 0.1, 1_000_000.0, 0.05, 0.05, 0.2, 0.01, posterior_uq=0.55)
        tel_breach = MarketTelemetry(0.1, 0.1, 1_000_000.0, 0.05, 0.05, 0.2, 0.01, posterior_uq=0.80)

        self.assertLess(gate.verify_and_bound(tel_high_uq, VN30_SPEC).max_position_usd, gate.verify_and_bound(tel_low_uq, VN30_SPEC).max_position_usd)
        breach_env = gate.verify_and_bound(tel_breach, VN30_SPEC)
        self.assertEqual(breach_env.max_position_usd, 0.0)
        self.assertEqual(breach_env.lock_reason, "BAYESIAN_POSTERIOR_UQ_BREACH")

    def test_strategy_certifier_blocks_overfit_and_approves_valid(self):
        overfit = StrategyBacktestReport("bot_overfit", is_sharpe=3.5, oos_sharpe=0.8, num_trials=200, purged_embargo_bars=10, oos_trades_count=120, max_drawdown_pct=0.08)
        self.assertFalse(certify_external_strategy(overfit).certified)

        valid = StrategyBacktestReport("bot_clean", is_sharpe=1.8, oos_sharpe=1.45, num_trials=10, purged_embargo_bars=10, oos_trades_count=150, max_drawdown_pct=0.06)
        verdict = certify_external_strategy(valid)
        self.assertTrue(verdict.certified)
        self.assertEqual(len(verdict.certificate_hash_sha256), 64)

    def test_adversarial_stress_generator_escalates_to_s3(self):
        path = generate_adversarial_stress_path("LIMIT_DOWN_T25", steps=25, seed=7)
        regimes = [classify_regime(s, compute_ofi(s), compute_basis(s)) for s in path]
        self.assertEqual(regimes[-1], "S3")

if __name__ == "__main__":
    unittest.main()
