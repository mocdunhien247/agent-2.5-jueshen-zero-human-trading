from __future__ import annotations

import csv
import io
import math as _math
import streamlit as st

def summarize_market_status_rows(rows, stale_threshold_sec=15.0):
    """Tổng hợp số lượng SAFE_LOCK(LOCKED)/PAPER/LIVE và trạng thái stale phục vụ UI."""
    counts = {"LOCKED": 0, "PAPER": 0, "LIVE": 0, "STALE": 0}
    if not rows:
        return counts
    for row in rows:
        status = str(row.get("status", "")).upper()
        if status in counts:
            counts[status] += 1
        age_sec = row.get("age_sec")
        if age_sec is not None and float(age_sec) > float(stale_threshold_sec):
            counts["STALE"] += 1
    return counts


def append_sparkline_point(history: dict, symbol: str, price: float, max_len: int = 60) -> list:
    sym = str(symbol).strip().upper()
    val = float(price)
    series = list(history.get(sym, []))
    if not (_math.isfinite(val) and val > 0.0):
        return series
    series.append(val)
    if len(series) > max_len:
        series = series[-max_len:]
    history[sym] = series
    return series


def build_market_status_matrix(
    ages_by_market=None,
    live_enabled: bool = True,
    stale_threshold_sec: float = 15.0,
) -> list:
    ages = ages_by_market or {}
    rows = []
    for market in ('VN', 'US', 'JP/KR/HK', 'CRYPTO'):
        entry = resolve_market_status(
            market,
            age_sec=ages.get(market),
            live_enabled=live_enabled,
            stale_threshold_sec=stale_threshold_sec,
        )
        entry['is_stale'] = entry['mode'] == 'LOCKED' and entry['reason'] in ('STALE_FEED', 'MISSING_AGE', 'INVALID_AGE')
        rows.append(entry)
    return rows


def render_market_status_matrix_ui(rows, st_module=None, status_filter='ALL', search_query=''):
    selected_status = status_filter
    selected_query = search_query
    target_probe = st_module if st_module is not None else globals().get('st')
    if target_probe is not None and hasattr(target_probe, 'selectbox'):
        try:
            selected_status = target_probe.selectbox('Lọc trạng thái', ['ALL', 'LIVE', 'PAPER', 'LOCKED', 'STALE'], index=0)
        except Exception:
            selected_status = status_filter
    if target_probe is not None and hasattr(target_probe, 'text_input'):
        try:
            selected_query = target_probe.text_input('Tìm thị trường / mã', value=search_query)
        except Exception:
            selected_query = search_query
    filtered_rows = filter_market_status_rows(rows, selected_status, selected_query)
    table = format_market_status_table(filtered_rows)
    summary = summarize_market_status_rows(rows)
    st_hook = st_module
    if st_hook is not None and hasattr(st_hook, 'caption'):
        st_hook.caption(f"Hiển thị {len(filtered_rows)}/{len(rows or [])} thị trường")
    if st_hook is not None and hasattr(st_hook, "caption"):
        st_hook.caption(
            f"SAFE_LOCK (PAPER): {summary['LOCKED']} | PAPER: {summary['PAPER']} | "
            f"LIVE: {summary['LIVE']} | STALE: {summary['STALE']}"
        )
    target = st_module
    if target is None:
        target = globals().get('st')
    if target is None or not hasattr(target, 'expander'):
        return table
    with target.expander('Ma trận trạng thái thị trường (LIVE / PAPER / SAFE_LOCK)', expanded=False):
        if hasattr(target, 'dataframe'):
            try:
                target.dataframe(table, width='stretch')
            except TypeError:
                target.dataframe(table, width='stretch')
        elif hasattr(target, 'table'):
            target.table(table)
        if hasattr(target, 'download_button'):
            target.download_button(
                label='Tải CSV trạng thái',
                data=build_status_csv_payload(filtered_rows),
                file_name='market_status_matrix.csv',
                mime='text/csv',
            )
    return table


def resolve_market_status(
    market: str,
    age_sec=None,
    live_enabled: bool = True,
    stale_threshold_sec: float = 15.0,
) -> dict:
    m = str(market or '').strip().upper()
    supported = {'VN', 'US', 'JP/KR/HK', 'CRYPTO'}
    if m not in supported:
        return {'market': m or 'UNKNOWN', 'mode': 'LOCKED', 'reason': 'UNKNOWN_MARKET'}
    if not live_enabled:
        return {'market': m, 'mode': 'PAPER', 'reason': 'FEED_DISABLED'}
    if age_sec is None:
        return {'market': m, 'mode': 'LOCKED', 'reason': 'MISSING_AGE'}
    try:
        age = float(age_sec)
    except (TypeError, ValueError):
        return {'market': m, 'mode': 'LOCKED', 'reason': 'INVALID_AGE'}
    if not _math.isfinite(age) or age < 0:
        return {'market': m, 'mode': 'LOCKED', 'reason': 'INVALID_AGE'}
    if age > float(stale_threshold_sec):
        return {'market': m, 'mode': 'LOCKED', 'reason': 'STALE_FEED'}
    mode = 'LIVE' if m == 'CRYPTO' else 'PAPER'
    reason = 'LIVE_1S_FRESH' if mode == 'LIVE' else 'HUMAN_PAPER_GUARD'
    return {'market': m, 'mode': mode, 'reason': reason}


def build_status_csv_payload(rows) -> str:
    import csv
    import io

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["market", "status", "age_sec"])
    writer.writeheader()
    for r in rows or []:
        age = r.get("age_sec")
        writer.writerow({
            "market": r.get("market", ""),
            "status": r.get("status", ""),
            "age_sec": "" if age is None else age,
        })
    return buf.getvalue()


def format_market_status_table(rows) -> list:
    formatted = []
    for r in (rows or []):
        formatted.append({
            'market': str(r.get('market', 'UNKNOWN')),
            'mode': str(r.get('mode', 'LOCKED')),
            'reason': str(r.get('reason', 'UNKNOWN')),
            'is_stale': bool(r.get('is_stale', False)),
        })
    return formatted


def filter_market_status_rows(rows, status_filter="ALL", search_query=""):
    st_f = (status_filter or "ALL").strip().upper()
    q = (search_query or "").strip().lower()
    out = []
    for r in rows or []:
        row_status = str(r.get("status", "")).upper()
        market_name = str(r.get("market", ""))
        if st_f != "ALL" and row_status != st_f:
            continue
        if q and q not in market_name.lower() and q not in row_status.lower():
            continue
        out.append(r)
    return out
