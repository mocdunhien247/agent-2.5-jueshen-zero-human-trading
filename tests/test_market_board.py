import unittest

from market_board import DEFAULT_BOARD_ROWS, build_price_board_html, filter_board_rows


class TestMarketBoard(unittest.TestCase):
    def test_filter_and_html_fail_closed(self):
        vn30 = filter_board_rows(DEFAULT_BOARD_ROWS, board="VN30")
        self.assertTrue(all(r["board"] == "VN30" for r in vn30))

        fpt = filter_board_rows(DEFAULT_BOARD_ROWS, query="FPT")
        self.assertEqual(len(fpt), 1)

        html = build_price_board_html(DEFAULT_BOARD_ROWS)
        self.assertIn("notranslate", html)
        self.assertIn("[HOLD]", html)
        self.assertIn("CTG", html)


if __name__ == "__main__":
    unittest.main()
