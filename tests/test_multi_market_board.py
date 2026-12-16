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
