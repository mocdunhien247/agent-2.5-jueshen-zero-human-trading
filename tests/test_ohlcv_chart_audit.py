import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from src.audit.chart_visual_audit import audit_chart_against_ohlcv
from src.market_data.ohlcv_structure_scanner import bars_from_rows, scan_ohlcv_candles


def _make_png(width: int, height: int) -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw_scanlines = (b"\x00" + b"\x00" * (width * 3)) * height
    idat = zlib.compress(raw_scanlines)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


class TestOhlcvChartAudit(unittest.TestCase):
    def test_upgraded_scanner_and_audit(self):
        bars = bars_from_rows([
            {"ts": "t1", "open": 100.0, "high": 102.0, "low": 99.0, "close": 101.5, "volume": 1000},
            {"ts": "t2", "open": 101.5, "high": 103.0, "low": 100.5, "close": 102.2, "volume": 1200},
            {"ts": "t3", "open": 102.2, "high": 104.0, "low": 101.0, "close": 103.5, "volume": 1100},
            {"ts": "t2", "open": 101.5, "high": 103.0, "low": 100.5, "close": 102.2, "volume": 1200},
        ])
        report = scan_ohlcv_candles("VN30F1M", bars)
        self.assertEqual(report.bar_count, 4)
        self.assertTrue(any(a.startswith("DUPLICATE_TS:") for a in report.anomalies))

        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "chart.png"
            img.write_bytes(_make_png(800, 500))
            ok = audit_chart_against_ohlcv(
                report,
                chart_image_path=img,
                rendered_regime=report.last_regime,
                rendered_dataset_sha256=report.dataset_sha256,
                rendered_bar_count=report.bar_count,
                rendered_atr=report.atr_wilder,
            )
            self.assertEqual(ok.status, "VERIFIED")
            self.assertEqual(ok.image_dimensions, (800, 500))
            self.assertFalse(ok.affects_execution)

            low_res = Path(tmp) / "tiny.png"
            low_res.write_bytes(_make_png(100, 60))
            warn = audit_chart_against_ohlcv(report, chart_image_path=low_res)
            self.assertEqual(warn.status, "CHART_MISMATCH_WARN")
            self.assertIn("LOW_RES_CHART", warn.notes)

    def test_invalid_ohlcv_bar_raises(self):
        bad = bars_from_rows([{"ts": "t1", "open": 100.0, "high": 98.0, "low": 99.0, "close": 101.0, "volume": 10}])
        with self.assertRaises(ValueError):
            scan_ohlcv_candles("HSI", bad)


if __name__ == "__main__":
    unittest.main()
