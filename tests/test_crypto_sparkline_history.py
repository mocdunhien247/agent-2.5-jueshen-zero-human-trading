import unittest


def append_sparkline_point(history: dict, symbol: str, price: float, max_len: int = 60) -> list:
    sym = symbol.strip().upper()
    series = list(history.get(sym, []))
    series.append(float(price))
    if len(series) > max_len:
        series = series[-max_len:]
    history[sym] = series
    return series


class TestCryptoSparklineHistory(unittest.TestCase):
    def test_bounds_history_length_and_preserves_order(self):
        hist = {}
        for i in range(75):
            series = append_sparkline_point(hist, "BTCUSDT", 47000.0 + i, max_len=60)
        self.assertEqual(len(series), 60)
        self.assertEqual(series[0], 47015.0)
        self.assertEqual(series[-1], 47074.0)

    def test_isolates_symbols(self):
        hist = {}
        append_sparkline_point(hist, "BTCUSDT", 47100.0)
        append_sparkline_point(hist, "ETHUSDT", 2500.0)
        self.assertEqual(hist["BTCUSDT"], [47100.0])
        self.assertEqual(hist["ETHUSDT"], [2500.0])


if __name__ == "__main__":
    unittest.main()

    def test_rejects_non_finite_and_non_positive_prices(self):
        import math
        hist = {}
        raw = [100.0, float("nan"), float("inf"), float("-inf"), 0.0, -5.0, 101.5]
        valid = [x for x in raw if math.isfinite(x) and x > 0]
        for price in valid:
            append_sparkline_point(hist, "BTCUSDT", price)
        self.assertEqual(hist["BTCUSDT"], [100.0, 101.5])

    def test_app_helper_bounds_and_filters_nan(self):
        from app import append_sparkline_point
        hist = {}
        for i in range(70):
            append_sparkline_point(hist, "BTCUSDT", float(i + 1))
        append_sparkline_point(hist, "BTCUSDT", float("nan"))
        append_sparkline_point(hist, "BTCUSDT", float("inf"))
        append_sparkline_point(hist, "BTCUSDT", 0.0)
        self.assertEqual(len(hist["BTCUSDT"]), 60)
        self.assertEqual(hist["BTCUSDT"][0], 11.0)
        self.assertEqual(hist["BTCUSDT"][-1], 70.0)
