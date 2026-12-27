import unittest
from src.risk.hedge_engine import (
    AdaptiveVolatilityTracker,
    MicrostructureSnapshot,
    classify_regime,
    compute_basis,
    compute_hedge_ratio,
    compute_liquidity_stress,
    compute_ofi,
)


class TestHedgeEngineV101(unittest.TestCase):
    def test_nan_input_triggers_fail_closed_s3(self):
        snap = MicrostructureSnapshot(
            spot=float("nan"), future=1480.0,
            bid_px=148.0, ask_px=148.5, bid_sz=100.0, ask_sz=100.0,
            prev_bid_px=148.0, prev_bid_sz=100.0, prev_ask_px=148.5, prev_ask_sz=100.0,
            drawdown=0.0,
        )
        self.assertEqual(classify_regime(snap, compute_ofi(snap), compute_basis(snap)), "S3")

    def test_adaptive_ewma_volatility_escalates_regime_earlier(self):
        tracker = AdaptiveVolatilityTracker(alpha=0.5, baseline_vol=0.005)
        tracker.update(100.0)
        vol = tracker.update(103.0)  # 3% jump -> high vol
        snap = MicrostructureSnapshot(
            spot=148000.0, future=1480.0,
            bid_px=148.0, ask_px=148.2, bid_sz=500.0, ask_sz=500.0,
            prev_bid_px=148.0, prev_bid_sz=500.0, prev_ask_px=148.2, prev_ask_sz=500.0,
            drawdown=0.036,  # Normally S1 (< 0.05), but under high EWMA vol escalates to S2
        )
        self.assertEqual(classify_regime(snap, 0.0, 0.0, ewma_vol=vol), "S2")

    def test_liquidity_evaporation_triggers_s2_and_boosts_hedge(self):
        snap = MicrostructureSnapshot(
            spot=148000.0, future=1475.0,
            bid_px=148.0, ask_px=148.2, bid_sz=50.0, ask_sz=950.0,
            prev_bid_px=148.0, prev_bid_sz=500.0, prev_ask_px=148.2, prev_ask_sz=500.0,
            drawdown=0.01,
        )
        stress = compute_liquidity_stress(snap)
        self.assertGreaterEqual(stress, 0.75)
        h_normal = compute_hedge_ratio("S2", -0.003, -100.0, liquidity_stress=0.0)
        h_stressed = compute_hedge_ratio("S2", -0.003, -100.0, liquidity_stress=stress)
        self.assertGreater(h_stressed, h_normal)


if __name__ == "__main__":
    unittest.main()
