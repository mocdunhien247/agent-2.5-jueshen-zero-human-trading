from __future__ import annotations

from typing import Any, Callable, Iterable


TERMINAL_CSS = """
<style>
.stApp { background-color: #0e1117; color: #e6edf3; }
div[data-testid="stMetric"] {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 8px 12px;
}
</style>
"""


def build_paper_signal_rows(rows: Iterable[dict[str, Any]] | None) -> list[dict[str, Any]]:
    signals: list[dict[str, Any]] = []
    for r in rows or []:
        market = str(r.get("market", "UNKNOWN"))
        status = str(r.get("status", "LOCKED")).upper()
        age = r.get("age_sec")
        stale = status in {"LOCKED", "STALE"} or (age is not None and float(age) > 300)
        signals.append(
            {
                "market": market,
                "status": status,
                "execution_mode": "BLOCKED (FAIL-CLOSED)" if stale else "PAPER_ONLY",
                "action": "HOLD" if stale else "WATCH_SIGNAL",
                "reason": "stale_or_locked" if stale else "feed_fresh_local_sim",
            }
        )
    return signals


def build_workspace_kpis(rows: Iterable[dict[str, Any]] | None, summary: dict[str, int] | None = None) -> dict[str, int]:
    row_list = list(rows or [])
    sum_map = summary or {}
    signals = build_paper_signal_rows(row_list)
    return {
        "total_markets": len(row_list),
        "live": int(sum_map.get("LIVE", 0)),
        "paper": int(sum_map.get("PAPER", 0)),
        "locked_or_stale": int(sum_map.get("LOCKED", 0)) + int(sum_map.get("STALE", 0)),
        "actionable_paper": sum(1 for s in signals if s["execution_mode"] == "PAPER_ONLY"),
    }


def render_trading_workspace_ui(
    rows: Iterable[dict[str, Any]] | None,
    st_module: Any = None,
    render_matrix_fn: Callable[..., Any] | None = None,
    logs: Iterable[str] | None = None,
) -> dict[str, Any]:
    row_list = list(rows or [])
    signals = build_paper_signal_rows(row_list)
    kpis = build_workspace_kpis(row_list)
    log_lines = list(logs or [])
    alerts = [s for s in signals if s["execution_mode"] != "PAPER_ONLY"]

    target = st_module if st_module is not None else globals().get("st")
    if target is None:
        return {"kpis": kpis, "signals": signals, "logs": log_lines, "alerts": alerts}

    if hasattr(target, "markdown"):
        try:
            target.markdown(TERMINAL_CSS, unsafe_allow_html=True)
        except Exception:
            pass

    if hasattr(target, "subheader"):
        target.subheader("AGENT -2.5 JUSHEN_ZERO — Terminal cục bộ (100% miễn phí / Paper & Fail-Closed)")

    # Thanh ticker / KPI trên cùng
    if hasattr(target, "columns"):
        try:
            top_cols = target.columns(4)
            metrics = [
                ("Thị trường", kpis["total_markets"]),
                ("LIVE", kpis["live"]),
                ("PAPER", kpis["paper"]),
                ("Khả dụng mô phỏng", kpis["actionable_paper"]),
            ]
            for col, (label, val) in zip(top_cols, metrics):
                if hasattr(col, "metric"):
                    col.metric(label, val)
        except Exception:
            pass

    # Bố cục 3 cột kiểu Fialda Web Terminal
    if hasattr(target, "columns"):
        try:
            c_left, c_mid, c_right = target.columns([1.2, 1.3, 1.0])
        except Exception:
            c_left = c_mid = c_right = target
    else:
        c_left = c_mid = c_right = target

    if render_matrix_fn is not None:
        render_matrix_fn(row_list, st_module=c_left)

    if hasattr(c_mid, "markdown"):
        c_mid.markdown("**Tín hiệu & Mô phỏng lệnh (Fail-Closed)**")
    if hasattr(c_mid, "dataframe"):
        try:
            c_mid.dataframe(signals, width="stretch")
        except TypeError:
            c_mid.dataframe(signals, use_container_width=True)

    if hasattr(c_right, "markdown"):
        c_right.markdown("**Cảnh báo & Nhật ký hệ thống**")
    if hasattr(c_right, "write"):
        if alerts:
            c_right.write([f"⚠️ {a['market']}: {a['status']} ({a['reason']})" for a in alerts])
        else:
            c_right.write(["✅ Không có cảnh báo STALE/LOCKED."])
        if log_lines:
            c_right.write(log_lines)

    return {"kpis": kpis, "signals": signals, "logs": log_lines, "alerts": alerts}
