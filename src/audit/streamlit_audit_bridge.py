from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.safety_gate.pre_patch_risk_predictor import predict_file_risk


def load_scan_widget_html(widget_path: str | Path = "src/audit/scan_widget.html") -> str:
    p = Path(widget_path)
    if not p.exists():
        return (
            "<div style='padding:12px;border:1px solid #ef4444;color:#fca5a5;'>"
            "FAIL-CLOSED: scan_widget.html not found."
            "</div>"
        )
    return p.read_text(encoding="utf-8")


def sync_widget_static_asset(
    widget_path: str | Path = "src/audit/scan_widget.html",
    static_dir: str | Path = ".streamlit_static",
) -> Path | None:
    src = Path(widget_path)
    if not src.exists():
        return None
    out_dir = Path(static_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    content = src.read_bytes()
    digest = hashlib.sha256(content).hexdigest()[:12]
    out_file = out_dir / f"scan_widget_{digest}.html"
    if not out_file.exists():
        out_file.write_bytes(content)
    return out_file


def run_pre_patch_audit(targets: tuple[str, ...] = (
    "app.py",
    "src/audit/streamlit_audit_bridge.py",
    "src/safety_gate/strategy_certifier.py",
    "src/safety_gate/pre_patch_risk_predictor.py",
)) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for rel in targets:
        p = Path(rel)
        if not p.exists():
            rows.append({
                "target": rel,
                "safe_to_apply": False,
                "findings_count": 1,
                "findings": ["FILE_NOT_FOUND"],
                "affects_execution": False,
            })
            continue
        rep = predict_file_risk(p)
        rows.append({
            "target": rel,
            "safe_to_apply": bool(rep.safe_to_apply),
            "findings_count": len(rep.findings),
            "findings": [f"{f.severity}:{f.code}@{f.line}" for f in rep.findings],
            "affects_execution": bool(rep.affects_execution),
        })
    return rows


def build_invariant_snapshot() -> dict[str, Any]:
    return {
        "mode": "PAPER_ONLY",
        "fail_closed": True,
        "live_execution": False,
        "affects_execution": False,
        "cost_usd": 0.0,
        "local_only": True,
    }


def dump_snapshot_json(snapshot: Any) -> str:
    return json.dumps(snapshot, indent=2, ensure_ascii=False)
