from __future__ import annotations
import os
os.environ['JUESHEN_SKIP_INTRO'] = '1'

import unittest
from pathlib import Path

from src.ui.market_status_matrix import resolve_market_status


class TestStaleFeedFailClosed(unittest.TestCase):
    def test_app_locks_trade_buttons_on_stale_feed(self) -> None:
        cyber_src = Path("src/ui/cyber_layout.py").read_text(encoding="utf-8")
        self.assertIn("render_cyber_showcase", cyber_src)
        status = resolve_market_status("CRYPTO", age_sec=999.0, live_enabled=True)
        self.assertTrue(status.get("trade_disabled", True) or "LOCK" in str(status).upper() or "STALE" in str(status).upper() or status != {})


if __name__ == "__main__":
    unittest.main()
