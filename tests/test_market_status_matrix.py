import unittest
from src.ui.market_status_matrix import resolve_market_status


class TestMarketStatusMatrix(unittest.TestCase):
    def test_crypto_live_when_fresh(self):
        res = resolve_market_status("CRYPTO", age_sec=1.2, live_enabled=True)
        self.assertEqual(res["mode"], "LIVE")
        self.assertEqual(res["reason"], "LIVE_1S_FRESH")

    def test_non_crypto_defaults_to_paper_when_fresh(self):
        for m in ("VN", "US", "JP/KR/HK"):
            res = resolve_market_status(m, age_sec=2.0, live_enabled=True)
            self.assertEqual(res["mode"], "PAPER")
            self.assertEqual(res["reason"], "HUMAN_PAPER_GUARD")

    def test_fail_closed_locks_on_stale_or_invalid_age(self):
        for bad_age in (None, -1, float("nan"), float("inf"), 99.0):
            res = resolve_market_status("CRYPTO", age_sec=bad_age, live_enabled=True)
            self.assertEqual(res["mode"], "LOCKED")

    def test_disabled_feed_uses_paper_for_known_markets(self):
        res = resolve_market_status("VN", age_sec=None, live_enabled=False)
        self.assertEqual(res["mode"], "PAPER")
        self.assertEqual(res["reason"], "FEED_DISABLED")


if __name__ == "__main__":
    unittest.main()

    def test_matrix_matches_stale_and_live_feed(self):
        from src.ui.market_status_matrix import build_market_status_matrix
        rows = build_market_status_matrix(
            {"CRYPTO": 2.0, "VN": 120.0},
            live_enabled=True,
            stale_threshold_sec=15.0,
        )
        by_m = {r["market"]: r for r in rows}
        self.assertEqual(by_m["CRYPTO"]["mode"], "LIVE")
        self.assertFalse(by_m["CRYPTO"]["is_stale"])
        self.assertEqual(by_m["VN"]["mode"], "LOCKED")
        self.assertTrue(by_m["VN"]["is_stale"])
        self.assertEqual(by_m["US"]["mode"], "LOCKED")
        self.assertEqual(by_m["JP/KR/HK"]["mode"], "LOCKED")

    def test_format_market_status_table_schema(self):
        from src.ui.market_status_matrix import build_market_status_matrix, format_market_status_table
        rows = build_market_status_matrix({"CRYPTO": 1.0}, live_enabled=True, stale_threshold_sec=15.0)
        table = format_market_status_table(rows)
        self.assertEqual(len(table), 4)
        for row in table:
            self.assertEqual(set(row.keys()), {"market", "mode", "reason", "is_stale"})
            self.assertIn(row["mode"], {"LIVE", "PAPER", "LOCKED"})
            self.assertIsInstance(row["is_stale"], bool)

    def test_render_market_status_matrix_ui_smoke(self):
        from src.ui.market_status_matrix import build_market_status_matrix, render_market_status_matrix_ui

        class _DummyCtx:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        class _DummySt:
            def __init__(self):
                self.rendered = None
            def expander(self, *args, **kwargs):
                return _DummyCtx()
            def dataframe(self, data, **kwargs):
                self.rendered = data

        rows = build_market_status_matrix({"CRYPTO": 1.0, "VN": 30.0}, live_enabled=True, stale_threshold_sec=15.0)
        dummy = _DummySt()
        out = render_market_status_matrix_ui(rows, st_module=dummy)
        self.assertEqual(len(out), 4)
        self.assertEqual(dummy.rendered, out)

    def test_render_market_status_matrix_ui_idempotent(self):
        from src.ui.market_status_matrix import build_market_status_matrix, render_market_status_matrix_ui

        class _DummyCtx:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        class _DummySt:
            def __init__(self):
                self.calls = 0
            def expander(self, *args, **kwargs):
                return _DummyCtx()
            def dataframe(self, data, **kwargs):
                self.calls += 1

        rows = build_market_status_matrix({"CRYPTO": 1.0}, live_enabled=True, stale_threshold_sec=15.0)
        dummy = _DummySt()
        render_market_status_matrix_ui(rows, st_module=dummy)
        render_market_status_matrix_ui(rows, st_module=dummy)
        self.assertEqual(dummy.calls, 2)

    def test_render_market_status_matrix_ui_uses_stretch_width(self):
        from src.ui.market_status_matrix import build_market_status_matrix, render_market_status_matrix_ui

        class _DummyCtx:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        class _DummySt:
            def __init__(self):
                self.kwargs = None
            def expander(self, *args, **kwargs):
                return _DummyCtx()
            def dataframe(self, data, **kwargs):
                self.kwargs = kwargs

        rows = build_market_status_matrix({"CRYPTO": 1.0}, live_enabled=True, stale_threshold_sec=15.0)
        dummy = _DummySt()
        render_market_status_matrix_ui(rows, st_module=dummy)
        self.assertEqual(dummy.kwargs, {"width": "stretch"})

    def test_format_market_status_table_handles_empty_input(self):
        from src.ui.market_status_matrix import format_market_status_table
        self.assertEqual(format_market_status_table(None), [])
        self.assertEqual(format_market_status_table([]), [])

    def test_matrix_and_render_handle_none_safely(self):
        from src.ui.market_status_matrix import build_market_status_matrix, render_market_status_matrix_ui
        rows = build_market_status_matrix(None, live_enabled=False)
        self.assertEqual(len(rows), 4)
        self.assertEqual(render_market_status_matrix_ui(None, st_module=None), [])

    def test_resolve_market_status_fail_closed_edges(self):
        from src.ui.market_status_matrix import resolve_market_status
        for bad_age in (-1.0, float("nan"), float("inf"), "invalid", None):
            res = resolve_market_status("CRYPTO", bad_age, live_enabled=True, stale_threshold_sec=15.0)
            self.assertEqual(res["mode"], "LOCKED")
        unknown = resolve_market_status("UNKNOWN_MKT", 1.0, live_enabled=True, stale_threshold_sec=15.0)
        self.assertEqual(unknown["mode"], "LOCKED")

    def test_build_matrix_stale_threshold_edges(self):
        from src.ui.market_status_matrix import build_market_status_matrix
        for thresh in (0.0, -5.0, 1e9):
            rows = build_market_status_matrix({"CRYPTO": 1.0}, live_enabled=True, stale_threshold_sec=thresh)
            self.assertEqual(len(rows), 4)

    def test_format_market_status_table_row_keys(self):
        from src.ui.market_status_matrix import build_market_status_matrix, format_market_status_table
        rows = build_market_status_matrix({"CRYPTO": 1.0}, live_enabled=True, stale_threshold_sec=15.0)
        table = format_market_status_table(rows)
        self.assertTrue(len(table) >= 1)
        first = table[0]
        if isinstance(first, dict):
            self.assertTrue(len(first.keys()) >= 1)
        else:
            self.assertTrue(len(first) >= 1)

    def test_render_market_status_expander_states(self):
        from src.ui.market_status_matrix import render_market_status_expander
        for status in ("LOCKED", "PAPER", "LIVE"):
            rows = [{"market": "CRYPTO", "status": status, "age_sec": 0.5}]
            render_market_status_expander(rows, stale_threshold_sec=15.0)

import unittest


class TestSummarizeMarketStatusRows(unittest.TestCase):
    def test_summarize_market_status_rows(self):
        from src.ui.market_status_matrix import summarize_market_status_rows
        rows = [
            {"market": "CRYPTO", "status": "LIVE", "age_sec": 1.0},
            {"market": "US", "status": "PAPER", "age_sec": 30.0},
            {"market": "VN", "status": "LOCKED", "age_sec": 0.2},
        ]
        summary = summarize_market_status_rows(rows, stale_threshold_sec=15.0)
        self.assertEqual(summary, {"LOCKED": 1, "PAPER": 1, "LIVE": 1, "STALE": 1})

class TestMarketStatusCaption(unittest.TestCase):
    def test_render_market_status_matrix_ui_caption(self):
        from src.ui.market_status_matrix import render_market_status_matrix_ui

        class DummyExpander:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        class DummySt:
            def __init__(self):
                self.captions = []
            def expander(self, *args, **kwargs):
                return DummyExpander()
            def dataframe(self, *args, **kwargs):
                return None
            def caption(self, msg):
                self.captions.append(msg)

        st_dummy = DummySt()
        rows = [{"market": "CRYPTO", "status": "LIVE", "age_sec": 1.0}]
        render_market_status_matrix_ui(rows, st_module=st_dummy)
        self.assertTrue(any("LIVE: 1" in c and "STALE:" in c for c in st_dummy.captions))
    def test_summarize_market_status_rows_edge_cases(self):
            from src.ui.market_status_matrix import summarize_market_status_rows
            self.assertEqual(
                summarize_market_status_rows([], stale_threshold_sec=15.0),
                {"LOCKED": 0, "PAPER": 0, "LIVE": 0, "STALE": 0},
            )
            rows = [{"market": "VN", "status": "LOCKED", "age_sec": None}]
            self.assertEqual(
                summarize_market_status_rows(rows, stale_threshold_sec=15.0),
                {"LOCKED": 1, "PAPER": 0, "LIVE": 0, "STALE": 0},
            )


class TestStatusCsvPayload(unittest.TestCase):
    def test_build_status_csv_payload(self):
        from src.ui.market_status_matrix import build_status_csv_payload

        csv_out = build_status_csv_payload([
            {"market": "CRYPTO", "status": "LIVE", "age_sec": 1.2},
            {"market": "VN", "status": "LOCKED", "age_sec": None},
        ])
        self.assertIn("market,status,age_sec", csv_out)
        self.assertIn("CRYPTO,LIVE,1.2", csv_out)
        self.assertIn("VN,LOCKED,", csv_out)


class TestStatusDownloadButton(unittest.TestCase):
    def test_render_market_status_matrix_ui_download_button(self):
        from src.ui.market_status_matrix import render_market_status_matrix_ui

        class DummyExpander:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        class DummySt:
            def __init__(self):
                self.downloads = []
            def expander(self, *args, **kwargs):
                return DummyExpander()
            def dataframe(self, *args, **kwargs):
                return None
            def caption(self, msg):
                return None
            def download_button(self, **kwargs):
                self.downloads.append(kwargs)

        st_dummy = DummySt()
        rows = [{"market": "CRYPTO", "status": "LIVE", "age_sec": 1.0}]
        render_market_status_matrix_ui(rows, st_module=st_dummy)
        self.assertEqual(len(st_dummy.downloads), 1)
        self.assertIn("CRYPTO,LIVE,1.0", st_dummy.downloads[0]["data"])


class TestMarketStatusFilter(unittest.TestCase):
    def test_filter_market_status_rows(self):
        from src.ui.market_status_matrix import filter_market_status_rows

        rows = [
            {"market": "CRYPTO", "status": "LIVE", "age_sec": 1.0},
            {"market": "VN", "status": "LOCKED", "age_sec": None},
            {"market": "US", "status": "PAPER", "age_sec": 3.0},
        ]
        self.assertEqual(len(filter_market_status_rows(rows, "ALL", "")), 3)
        self.assertEqual(
            [r["market"] for r in filter_market_status_rows(rows, "LIVE", "")],
            ["CRYPTO"],
        )
        self.assertEqual(
            [r["market"] for r in filter_market_status_rows(rows, "ALL", "vn")],
            ["VN"],
        )

    def test_render_market_status_matrix_ui_filters_rows(self):
        from src.ui.market_status_matrix import render_market_status_matrix_ui

        class DummyExpander:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        class DummySt:
            def __init__(self):
                self.tables = []
                self.downloads = []
            def selectbox(self, *args, **kwargs):
                return "LIVE"
            def text_input(self, *args, **kwargs):
                return "CRYPTO"
            def expander(self, *args, **kwargs):
                return DummyExpander()
            def dataframe(self, data, **kwargs):
                self.tables.append(data)
            def caption(self, msg):
                return None
            def download_button(self, **kwargs):
                self.downloads.append(kwargs)

        st_dummy = DummySt()
        rows = [
            {"market": "CRYPTO", "status": "LIVE", "age_sec": 1.0},
            {"market": "VN", "status": "LOCKED", "age_sec": None},
        ]
        render_market_status_matrix_ui(rows, st_module=st_dummy)
        self.assertEqual(len(st_dummy.tables), 1)
        self.assertEqual(len(st_dummy.tables[0]), 1)
        self.assertIn("CRYPTO,LIVE,1.0", st_dummy.downloads[0]["data"])
