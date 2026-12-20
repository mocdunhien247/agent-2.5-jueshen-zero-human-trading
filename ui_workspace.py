from __future__ import annotations

from typing import Any, Callable, Iterable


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

    target = st_module if st_module is not None else globals().get("st")
    if target is None:
        return {"kpis": kpis, "signals": signals, "logs": log_lines}

    if hasattr(target, "subheader"):
        target.subheader("AGENT -2.5 JUSHEN_ZERO — Workspace cục bộ (100% miễn phí / Không nối tiền thật)")

    if hasattr(target, "columns"):
        try:
            cols = target.columns(4)
            metrics = [
                ("Thị trường", kpis["total_markets"]),
                ("LIVE", kpis["live"]),
                ("PAPER", kpis["paper"]),
                ("Khả dụng mô phỏng", kpis["actionable_paper"]),
            ]
            for col, (label, val) in zip(cols, metrics):
                if hasattr(col, "metric"):
                    col.metric(label, val)
        except Exception:
            pass

    tabs = None
    if hasattr(target, "tabs"):
        try:
            tabs = target.tabs(["Tổng quan & Trạng thái", "Tín hiệu & Mô phỏng lệnh", "Nhật ký & Kiểm tra"])
        except Exception:
            tabs = None

    tab_overview = tabs[0] if tabs and len(tabs) >= 3 else target
    tab_signals = tabs[1] if tabs and len(tabs) >= 3 else target
    tab_logs = tabs[2] if tabs and len(tabs) >= 3 else target

    if render_matrix_fn is not None:
        render_matrix_fn(row_list, st_module=tab_overview)

    if hasattr(tab_signals, "dataframe"):
        try:
            tab_signals.dataframe(signals, width="stretch")
        except TypeError:
            tab_signals.dataframe(signals, use_container_width=True)

    if hasattr(tab_logs, "write"):
        tab_logs.write(log_lines or ["Chưa có log phiên hiện tại; đang chạy chế độ fail-closed cục bộ."])

    return {"kpis": kpis, "signals": signals, "logs": log_lines}
