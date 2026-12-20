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

MARKET_LABELS = {
    "VN": "VN",
    "US": "US",
    "JP/KR/HK": "JP/KR/HK",
    "CRYPTO": "CRYPTO",
}


def build_sample_paper_rows() -> list[dict[str, Any]]:
    return [
        {"market": "CRYPTO", "status": "PAPER", "age_sec": 3.0},
        {"market": "US", "status": "PAPER", "age_sec": 12.0},
    ]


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


def render_trading_workspace_ui(
    rows: Iterable[dict[str, Any]] | None,
    st_module: Any = None,
    render_matrix_fn: Callable[..., Any] | None = None,
    logs: Iterable[str] | None = None,
    summary: dict[str, int] | None = None,
    include_sample_paper: bool = False,
) -> dict[str, Any]:
    row_list = list(rows or [])
    if include_sample_paper:
        row_list = row_list + build_sample_paper_rows()

    signals = build_paper_signal_rows(row_list)
    kpis = build_workspace_kpis(row_list, summary=summary)
    series = build_local_series(row_list)
    log_lines = list(logs or [])
    alerts = [s for s in signals if s["mode"] != "PAPER_ONLY"]

    target = st_module if st_module is not None else globals().get("st")
    if target is None:
        return {"kpis": kpis, "signals": signals, "logs": log_lines, "alerts": alerts, "series": series}

    if hasattr(target, "markdown"):
        try:
            target.markdown('<meta name="google" content="notranslate">' + TERMINAL_CSS, unsafe_allow_html=True)
        except Exception:
            pass

    if hasattr(target, "subheader"):
        target.subheader("AGENT -2.5 JUSHEN_ZERO — Local Terminal (100% Free / Paper & Fail-Closed)")

    use_sample = bool(include_sample_paper)
    if hasattr(target, "checkbox"):
        try:
            use_sample = bool(
                target.checkbox(
                    "Load local PAPER fixture (unlock sim)",
                    value=use_sample,
                    key="jueshen_sample_paper_fixture",
                )
            )
        except Exception:
            pass

    if use_sample and not include_sample_paper:
        row_list = row_list + build_sample_paper_rows()
        signals = build_paper_signal_rows(row_list)
        kpis = build_workspace_kpis(row_list, summary=summary)
        series = build_local_series(row_list)
        alerts = [s for s in signals if s["mode"] != "PAPER_ONLY"]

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
        render_matrix_fn(row_list, st_module=c_left)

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
            chart_vals = [pt["index"] for pt in series]
            c_right.line_chart(chart_vals)
        except Exception:
            pass

    if alerts and hasattr(c_right, "caption"):
        for a in alerts:
            lbl = MARKET_LABELS.get(a["market"], a["market"])
            c_right.caption(f"LOCKED · {lbl} ({a['reason']})")
    elif hasattr(c_right, "caption"):
        c_right.caption("All feeds healthy (PAPER_ONLY).")

    if log_lines and hasattr(c_right, "code"):
        c_right.code("\n".join(log_lines[-8:]), language="text")

    return {"kpis": kpis, "signals": signals, "logs": log_lines, "alerts": alerts, "series": series}
