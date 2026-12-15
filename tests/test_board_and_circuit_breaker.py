import unittest

from src.market_physics.board_feed import ElectronicBoardRow, PriceLevel, get_board_row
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
        row = get_board_row("ACB")
        tele = row.to_telemetry()
        signals = row.to_breakout_signals()
        self.assertGreater(tele.effective_depth_usd, 0.0)
        self.assertAlmostEqual(signals.breakout_move_pct, 0.005, places=5)
        self.assertEqual(signals.session_phase, "CONTINUOUS")

    def test_circuit_breaker_trips_on_consecutive_blocks_and_budget(self):
        breaker = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=50_000.0)
        s1 = breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        s2 = breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        self.assertFalse(s1.tripped)
        self.assertFalse(s2.tripped)
        self.assertEqual(s2.consecutive_blocks, 2)

        # Một lệnh APPROVED dương tiền sẽ reset chuỗi block liên tiếp
        s_ok = breaker.record_outcome("APPROVED", 10_000.0)
        self.assertFalse(s_ok.tripped)
        self.assertEqual(s_ok.consecutive_blocks, 0)
        self.assertAlmostEqual(s_ok.cumulative_allocated_usd, 10_000.0)

        # 3 lần BLOCKED_PRE_ACTION liên tiếp kích hoạt ngắt mạch
        breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        s3 = breaker.record_outcome("BLOCKED_PRE_ACTION", 0.0)
        self.assertTrue(s3.tripped)
        self.assertEqual(s3.consecutive_blocks, 3)
        self.assertIn("TOXIC_STREAK_HALT(3_CONSECUTIVE_BLOCKS)", s3.trip_reason)

        # Kiểm tra ngắt mạch khi vượt hạn mức phân bổ phiên
        budget_breaker = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=20_000.0)
        sb = budget_breaker.record_outcome("APPROVED", 25_000.0)
        self.assertTrue(sb.tripped)
        self.assertIn("SESSION_BUDGET_CAP_BREACH", sb.trip_reason)


if __name__ == "__main__":
    unittest.main()
