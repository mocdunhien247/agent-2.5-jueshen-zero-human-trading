from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

from src.market_data.ohlcv_structure_scanner import ScanReport


@dataclass(frozen=True)
class VisualAuditResult:
    status: str  # VERIFIED | CHART_MISMATCH_WARN | UNAVAILABLE
    dataset_sha256: str
    image_sha256: Optional[str]
    image_dimensions: Optional[Tuple[int, int]]
    notes: str
    affects_execution: bool = False


def _read_png_dimensions(data: bytes) -> Optional[Tuple[int, int]]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if data[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", data[16:24])
    return (int(w), int(h))


def audit_chart_against_ohlcv(
    report: ScanReport,
    *,
    chart_image_path: Optional[Path] = None,
    rendered_regime: Optional[str] = None,
    rendered_dataset_sha256: Optional[str] = None,
    rendered_bar_count: Optional[int] = None,
    rendered_atr: Optional[float] = None,
    atr_rel_tolerance: float = 0.05,
) -> VisualAuditResult:
    """
    Hậu kiểm ảnh chart ngoại tuyến (không nằm trên đường dẫn ký lệnh).
    Kiểm tra thêm kích thước PNG, bar_count, độ lệch ATR và regime.
    """
    image_hash: Optional[str] = None
    dims: Optional[Tuple[int, int]] = None

    if chart_image_path is not None:
        if not chart_image_path.exists() or not chart_image_path.is_file():
            return VisualAuditResult(
                status="UNAVAILABLE",
                dataset_sha256=report.dataset_sha256,
                image_sha256=None,
                image_dimensions=None,
                notes="CHART_IMAGE_MISSING",
                affects_execution=False,
            )
        raw = chart_image_path.read_bytes()
        image_hash = hashlib.sha256(raw).hexdigest()
        dims = _read_png_dimensions(raw)
        if dims is not None and (dims[0] < 200 or dims[1] < 120):
            return VisualAuditResult(
                status="CHART_MISMATCH_WARN",
                dataset_sha256=report.dataset_sha256,
                image_sha256=image_hash,
                image_dimensions=dims,
                notes=f"LOW_RES_CHART:{dims[0]}x{dims[1]}",
                affects_execution=False,
            )

    if rendered_dataset_sha256 and rendered_dataset_sha256 != report.dataset_sha256:
        return VisualAuditResult(
            status="CHART_MISMATCH_WARN",
            dataset_sha256=report.dataset_sha256,
            image_sha256=image_hash,
            image_dimensions=dims,
            notes="RENDERED_CHART_HASH_MISMATCH",
            affects_execution=False,
        )

    if rendered_bar_count is not None and rendered_bar_count != report.bar_count:
        return VisualAuditResult(
            status="CHART_MISMATCH_WARN",
            dataset_sha256=report.dataset_sha256,
            image_sha256=image_hash,
            image_dimensions=dims,
            notes=f"BAR_COUNT_DIFF:{rendered_bar_count}!={report.bar_count}",
            affects_execution=False,
        )

    if rendered_atr is not None and report.atr_wilder > 0:
        rel_diff = abs(rendered_atr - report.atr_wilder) / report.atr_wilder
        if rel_diff > atr_rel_tolerance:
            return VisualAuditResult(
                status="CHART_MISMATCH_WARN",
                dataset_sha256=report.dataset_sha256,
                image_sha256=image_hash,
                image_dimensions=dims,
                notes=f"ATR_DIFF:{round(rel_diff, 4)}>{atr_rel_tolerance}",
                affects_execution=False,
            )

    if rendered_regime and rendered_regime != report.last_regime:
        return VisualAuditResult(
            status="CHART_MISMATCH_WARN",
            dataset_sha256=report.dataset_sha256,
            image_sha256=image_hash,
            image_dimensions=dims,
            notes=f"REGIME_DIFF:{rendered_regime}!={report.last_regime}",
            affects_execution=False,
        )

    return VisualAuditResult(
        status="VERIFIED",
        dataset_sha256=report.dataset_sha256,
        image_sha256=image_hash,
        image_dimensions=dims,
        notes="OHLCV_AND_VISUAL_AUDIT_ALIGNED",
        affects_execution=False,
    )
