from __future__ import annotations

import csv
import io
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

MARKET_LABELS = {
    "VN": "VN",
    "US": "US",
    "JP/KR/HK": "JP/KR/HK",
    "CRYPTO": "CRYPTO",
}

STATUS_FILTERS = ("ALL", "LIVE", "PAPER", "LOCKED", "STALE")


def build_sample_paper_rows() -> list[dict[str, Any]]:
    return [
        {"market": "CRYPTO", "status": "PAPER", "age_sec": 3.0},
        {"market": "US", "status": "PAPER", "age_sec": 12.0},
    ]


def filter_rows_by_status(
    rows: Iterable[dict[str, Any]] | None,
    status_filter: str = "ALL",
) -> list[dict[str, Any]]:
    row_list = list(rows or [])
    normalized = str(status_filter or "ALL").upper().strip()
    if normalized in {"", "ALL"}:
        return row_list
    return [r for r in row_list if str(r.get("status", "")).upper() == normalized]


def build_local_series(rows: Iterable[dict[str, Any]] | None) -> list[dict[str, Any]]:
    row_list = list(rows or [])
    base = 100.0
    series: list[dict[str, Any]] = []
    for idx, r in enumerate(row_list or [{"market": "LOCKED", "status": "LOCKED"}], start=1):
        status = str(r.get("status", "LOCKED")).upper()
        delta = 1.2 if status == "LIVE" else (0.5 if status == "PAPER" else 0.0)
        base = round(base + delta, 2)
        series.append({"step": idx, "market": str(r.get("market", "N/A")), "index": base})
    return series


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
                "mode": "LOCKED" if stale else "PAPER_ONLY",
                "action": "HOLD" if stale else "WATCH",
                "reason": "stale_or_locked" if stale else "fresh_local_sim",
            }
        )
    return signals


def build_workspace_kpis(
    rows: Iterable[dict[str, Any]] | None,
    summary: dict[str, int] | None = None,
) -> dict[str, int]:
    row_list = list(rows or [])
    signals = build_paper_signal_rows(row_list)
    live_cnt = sum(1 for r in row_list if str(r.get("status", "")).upper() == "LIVE")
    paper_cnt = sum(1 for r in row_list if str(r.get("status", "")).upper() == "PAPER")
    locked_cnt = sum(1 for r in row_list if str(r.get("status", "")).upper() in {"LOCKED", "STALE"})
    actionable = sum(1 for s in signals if s["mode"] == "PAPER_ONLY")

    if summary:
        live_cnt = int(summary.get("LIVE", live_cnt))
        paper_cnt = int(summary.get("PAPER", paper_cnt))
        locked_cnt = int(summary.get("LOCKED", 0)) + int(summary.get("STALE", 0))

    return {
        "total_markets": len(row_list),
        "live": live_cnt,
        "paper": paper_cnt,
        "locked_or_stale": locked_cnt,
        "actionable_paper": actionable,
    }


def build_fail_closed_counts(signals: Iterable[dict[str, Any]] | None) -> dict[str, int]:
    sig_list = list(signals or [])
    blocked = sum(1 for s in sig_list if str(s.get("mode", "")).upper() == "LOCKED")
    hold = sum(1 for s in sig_list if str(s.get("action", "")).upper() == "HOLD")
    return {"blocked": blocked, "hold": hold}


def build_session_summary_csv(
    signals: Iterable[dict[str, Any]] | None,
    logs: Iterable[str] | None = None,
) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["record_type", "market", "status", "mode", "action", "detail"])
    for s in signals or []:
        writer.writerow(
            [
                "signal",
                s.get("market", ""),
                s.get("status", ""),
                s.get("mode", ""),
                s.get("action", ""),
                s.get("reason", ""),
            ]
        )
    for line in logs or []:
        writer.writerow(["log", "", "", "", "", str(line)])
    return buf.getvalue()


def render_trading_workspace_ui(
    rows: Iterable[dict[str, Any]] | None,
    st_module: Any = None,
    render_matrix_fn: Callable[..., Any] | None = None,
    logs: Iterable[str] | None = None,
    summary: dict[str, int] | None = None,
    include_sample_paper: bool = False,
    status_filter: str = "ALL",
) -> dict[str, Any]:
    base_rows = list(rows or [])
    if include_sample_paper:
        base_rows = base_rows + build_sample_paper_rows()

    target = st_module if st_module is not None else globals().get("st")
    use_sample = bool(include_sample_paper)
    selected_filter = str(status_filter or "ALL").upper()

    if target is not None:
        if hasattr(target, "markdown"):
            try:
                target.markdown('<meta name="google" content="notranslate">' + TERMINAL_CSS, unsafe_allow_html=True)
            except Exception:
                pass
        if hasattr(target, "subheader"):
            target.subheader("AGENT -2.5 JUSHEN_ZERO — Local Terminal (100% Free / Paper & Fail-Closed)")
        if hasattr(target, "columns"):
            try:
                ctrl_left, ctrl_right = target.columns([1.2, 1.0])
                if hasattr(ctrl_left, "selectbox"):
                    selected_filter = str(
                        ctrl_left.selectbox(
                            "Status filter",
                            list(STATUS_FILTERS),
                            index=list(STATUS_FILTERS).index(selected_filter)
                            if selected_filter in STATUS_FILTERS
                            else 0,
                            key="jueshen_status_filter",
                        )
                    )
                if hasattr(ctrl_right, "checkbox"):
                    use_sample = bool(
                        ctrl_right.checkbox(
                            "Load local PAPER fixture (unlock sim)",
                            value=use_sample,
                            key="jueshen_sample_paper_fixture",
                        )
                    )
            except Exception:
                pass

    if use_sample and not include_sample_paper:
        base_rows = base_rows + build_sample_paper_rows()

    filtered_rows = filter_rows_by_status(base_rows, selected_filter)
    signals = build_paper_signal_rows(filtered_rows)
    kpis = build_workspace_kpis(filtered_rows, summary=summary if selected_filter == "ALL" else None)
    series = build_local_series(filtered_rows)
    log_lines = list(logs or [])
    alerts = [s for s in signals if s["mode"] != "PAPER_ONLY"]
    fail_closed_counts = build_fail_closed_counts(signals)
    csv_payload = build_session_summary_csv(signals, log_lines)

    if target is None:
        return {
            "kpis": kpis,
            "signals": signals,
            "logs": log_lines,
            "alerts": alerts,
            "series": series,
            "csv": csv_payload,
            "fail_closed_counts": fail_closed_counts,
            "status_filter": selected_filter,
        }

    if hasattr(target, "columns"):
        try:
            top_cols = target.columns(4)
            metrics = [
                ("Markets", kpis["total_markets"]),
                ("LIVE", kpis["live"]),
                ("PAPER", kpis["paper"]),
                ("Locked / Stale", kpis["locked_or_stale"]),
            ]
            for col, (label, val) in zip(top_cols, metrics):
                if hasattr(col, "metric"):
                    col.metric(label, val)
        except Exception:
            pass

    if hasattr(target, "columns"):
        try:
            c_left, c_mid, c_right = target.columns([1.15, 1.35, 1.0])
        except Exception:
            c_left = c_mid = c_right = target
    else:
        c_left = c_mid = c_right = target

    if render_matrix_fn is not None:
        render_matrix_fn(filtered_rows, st_module=c_left)

    if hasattr(c_mid, "markdown"):
        c_mid.markdown("**Signals & Paper Queue (Fail-Closed)**")
    if hasattr(c_mid, "dataframe"):
        try:
            c_mid.dataframe(signals, width="stretch", hide_index=True)
        except TypeError:
            try:
                c_mid.dataframe(signals, use_container_width=True)
            except Exception:
                c_mid.dataframe(signals)

    if hasattr(c_right, "markdown"):
        c_right.markdown("**Local Index Curve & Alerts**")
    if hasattr(c_right, "line_chart"):
        try:
            c_right.line_chart([pt["index"] for pt in series])
        except Exception:
            pass

    if alerts and hasattr(c_right, "caption"):
        for a in alerts:
            lbl = MARKET_LABELS.get(a["market"], a["market"])
            c_right.caption(f"LOCKED · {lbl} ({a['reason']})")
    elif hasattr(c_right, "caption"):
        c_right.caption("All feeds healthy (PAPER_ONLY).")
    if hasattr(c_right, "caption"):
        c_right.caption(f"Fail-Closed: BLOCKED={fail_closed_counts['blocked']} | HOLD={fail_closed_counts['hold']}")

    merged_logs = log_lines + [f"ALERT {a['market']}: {a['status']}" for a in alerts]
    if merged_logs and hasattr(c_right, "code"):
        c_right.code("\n".join(merged_logs[-8:]), language="text")

    if hasattr(c_right, "download_button"):
        try:
            c_right.download_button(
                "Export session CSV",
                data=csv_payload,
                file_name="jueshen_session_summary.csv",
                mime="text/csv",
                key="jueshen_export_csv",
            )
        except Exception:
            pass

    render_price_board_section(target)
    return {
        "kpis": kpis,
        "signals": signals,
        "logs": log_lines,
        "alerts": alerts,
        "series": series,
        "csv": csv_payload,
        "fail_closed_counts": fail_closed_counts,
        "status_filter": selected_filter,
    }


def render_price_board_section(
    st_module: Any,
    board_rows: Iterable[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    from market_board import DEFAULT_BOARD_ROWS, build_price_board_html, filter_board_rows

    rows = list(board_rows) if board_rows is not None else DEFAULT_BOARD_ROWS
    query = ""
    board = "ALL"

    if st_module is not None:
        if hasattr(st_module, "markdown"):
            st_module.markdown("### Bảng giá trực tuyến (Local / Fail-Closed)")
        if hasattr(st_module, "columns"):
            try:
                c1, c2 = st_module.columns([1.2, 2.0])
                if hasattr(c1, "selectbox"):
                    board = str(c1.selectbox("Bảng", ["ALL", "VN30", "HOSE"], key="jueshen_board_tab"))
                if hasattr(c2, "text_input"):
                    query = str(c2.text_input("Tìm mã CK", value="", key="jueshen_board_search"))
            except Exception:
                pass

    filtered = filter_board_rows(rows, query=query, board=board)
    if st_module is not None and hasattr(st_module, "markdown"):
        try:
            st_module.markdown(build_price_board_html(filtered), unsafe_allow_html=True)
        except Exception:
            pass
    return filtered
