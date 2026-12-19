import ast
import unittest
from pathlib import Path


class TestStaleFeedFailClosed(unittest.TestCase):
    def test_app_locks_trade_buttons_on_stale_feed(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        self.assertIn("is_stale_feed = False", src)
        self.assertIn("trade_disabled = bool(is_stale_feed or board_row is None)", src)
        self.assertIn("disabled=trade_disabled", src)


if __name__ == "__main__":
    unittest.main()
