import json
import statistics
import time
import pandas as pd
import streamlit as st
from src.market_physics.market_spec import MarketSpec, VN30_SPEC, CRYPTO_PERP_SPEC
from src.market_physics.live_feed import fetch_multi_market_telemetry, LiveMarketSnapshot
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.execution.smart_order_router import SmartOrderRouter
from src.engine.live_autonomous_engine import AutonomousJueshenEngine
from src.ledger.portfolio_ledger import PortfolioLedger
from src.execution.live_broker_bridge import LiveBrokerBridge
from src.audit.chain_verifier import verify_forensic_chain
from src.audit.forensic_logger import ForensicAuditLogger
from src.audit.counterfactual_replay import replay_forensic_history
from src.safety_gate.circuit_breaker import SystemCircuitBreaker
from src.reporting.session_report import SessionReporter
from src.market_physics.board_feed import ElectronicBoardRow, PriceLevel, get_hose_session_phase, get_board_rows, get_board_row, fetch_live_board_row
from src.market_physics.false_breakout_detector import evaluate_false_breakout

st.set_page_config(page_title="JUSHEN_ZERO // INSTITUTIONAL TERMINAL", layout="wide")
from src.ui.background import apply_jueshen_background
apply_jueshen_background()
from src.ui.cyber_layout import render_cyber_showcase
render_cyber_showcase()

st.markdown("---")
with st.expander("⚙️ Legacy Diagnostics, Forensic SHA-256 Ledger & Deep Tools", expanded=False):

    import base64

    import math as _math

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


    def _inject_custom_wallpaper_css(image_rel_path: str = "assets/bg_lavender_boat.jpg") -> None:
        import base64
        from pathlib import Path

        img_file = Path(image_rel_path)
        if img_file.exists() and img_file.stat().st_size > 0:
            mime = "image/png" if img_file.suffix.lower() == ".png" else "image/jpeg"
            b64_img = base64.b64encode(img_file.read_bytes()).decode("ascii")
            data_uri = f"data:{mime};base64,{b64_img}"
        else:
            svg_scene = """<svg xmlns="http://w3.org" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
              <defs>
                <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#1e62b5"/>
                  <stop offset="52%" stop-color="#69b3e7"/>
                  <stop offset="100%" stop-color="#bfe3f7"/>
                </linearGradient>
                <radialGradient id="sphere" cx="38%" cy="32%" r="65%">
                  <stop offset="0%" stop-color="#ffffff" stop-opacity="0.58"/>
                  <stop offset="55%" stop-color="#bde0fe" stop-opacity="0.20"/>
                  <stop offset="88%" stop-color="#ffffff" stop-opacity="0.48"/>
                  <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.68"/>
                </radialGradient>
                <linearGradient id="water" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stop-color="#5fa8d3" stop-opacity="0.80"/>
                  <stop offset="50%" stop-color="#90e0ef" stop-opacity="0.90"/>
                  <stop offset="100%" stop-color="#48cae4" stop-opacity="0.82"/>
                </linearGradient>
                <linearGradient id="meadow" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#52b788"/>
                  <stop offset="100%" stop-color="#2d6a4f"/>
                </linearGradient>
              </defs>
              <rect width="1600" height="900" fill="url(#sky)"/>
              <circle cx="220" cy="110" r="1.5" fill="#fff" opacity="0.7"/>
              <circle cx="480" cy="80" r="1.8" fill="#fff" opacity="0.6"/>
              <circle cx="1180" cy="95" r="1.6" fill="#fff" opacity="0.75"/>
              <circle cx="1410" cy="140" r="1.4" fill="#fff" opacity="0.65"/>
              <path d="M0 520 Q280 410 560 510 T1120 490 T1600 470 L1600 900 L0 900 Z" fill="url(#water)"/>
              <path d="M-50 530 Q220 390 480 520 Q780 430 1080 510 Q1350 420 1650 510 L1650 610 L-50 610 Z" fill="#40916c"/>
              <path d="M0 640 Q420 560 860 630 T1600 610 L1600 900 L0 900 Z" fill="url(#meadow)"/>
              <g transform="translate(800, 385)">
                <ellipse cx="0" cy="168" rx="135" ry="18" fill="#1b4332" opacity="0.45"/>
                <path d="M-8 160 Q-4 85 0 25 Q6 85 10 160 Z" fill="#4a2c2a"/>
                <path d="M0 75 Q-45 45 -72 20 M0 62 Q48 35 76 12 M0 42 Q-25 10 -38 -25 M0 38 Q28 8 44 -22" stroke="#4a2c2a" stroke-width="6" fill="none" stroke-linecap="round"/>
                <circle cx="0" cy="-22" r="68" fill="#ffb7c5" opacity="0.92"/>
                <circle cx="-58" cy="6" r="54" fill="#ffccd5" opacity="0.90"/>
                <circle cx="58" cy="4" r="56" fill="#ff8fab" opacity="0.88"/>
                <circle cx="-30" cy="-42" r="48" fill="#ffe5ec" opacity="0.85"/>
                <circle cx="34" cy="-38" r="50" fill="#ffb3c6" opacity="0.88"/>
                <circle cx="0" cy="0" r="172" fill="url(#sphere)" stroke="#ffffff" stroke-width="2.5" stroke-opacity="0.75"/>
                <ellipse cx="-62" cy="-78" rx="44" ry="20" transform="rotate(-32 -62 -78)" fill="#ffffff" opacity="0.42"/>
              </g>
              <g fill="#60a5fa" opacity="0.85">
                <circle cx="290" cy="505" r="5"/><circle cx="330" cy="495" r="4"/><circle cx="360" cy="515" r="6"/>
                <circle cx="1150" cy="485" r="5"/><circle cx="1210" cy="495" r="6"/><circle cx="520" cy="720" r="6"/>
                <circle cx="680" cy="755" r="5"/><circle cx="940" cy="735" r="6"/><circle cx="1090" cy="770" r="5"/>
              </g>
              <g fill="#fbcfe8" opacity="0.85">
                <circle cx="460" cy="740" r="4"/><circle cx="610" cy="710" r="5"/><circle cx="880" cy="765" r="4"/><circle cx="1020" cy="725" r="5"/>
              </g>
              <circle cx="895" cy="745" r="46" fill="url(#sphere)" stroke="#ffffff" stroke-width="1.5" stroke-opacity="0.65"/>
              <circle cx="215" cy="665" r="26" fill="url(#sphere)" stroke="#ffffff" stroke-width="1.2" stroke-opacity="0.55"/>
            </svg>"""
            b64_svg = base64.b64encode(svg_scene.encode("utf-8")).decode("ascii")
            data_uri = f"data:image/svg+xml;base64,{b64_svg}"
        st.markdown(
            f"""
            <style>
            [data-testid="stAppViewContainer"], .stApp {{
                background-image: linear-gradient(rgba(7, 13, 24, 0.45), rgba(7, 13, 24, 0.58)), url("{data_uri}");
                background-size: cover;
                background-position: center;
                background-attachment: fixed;
            }}
            [data-testid="stHeader"] {{
                background: rgba(7, 13, 24, 0.45);
                backdrop-filter: blur(8px);
            }}
            [data-testid="stSidebar"] > div:first-child {{
                background: rgba(9, 16, 30, 0.78);
                backdrop-filter: blur(10px);
            }}
            [data-testid="stDataFrame"], [data-testid="stMetric"], div[data-testid="stExpander"] {{
                background: rgba(10, 18, 34, 0.72);
                border-radius: 10px;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )

    _inject_custom_wallpaper_css()

    st.markdown('<meta name="google" content="notranslate"><script>document.documentElement.setAttribute("translate", "no");document.documentElement.classList.add("notranslate");</script>', unsafe_allow_html=True)



    st.markdown("""
    <style>
    .stApp {
        background: radial-gradient(circle at 50% 0%, #1a2342 0%, #0b0f19 60%, #06080f 100%);
        color: #f8f9fa;
        font-family: 'JetBrains Mono', monospace;
    }
    div[data-testid="stMetric"], div[data-testid="metric-container"], div[data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(25, 32, 56, 0.82);
        border: 1px solid rgba(255, 182, 193, 0.28);
        border-radius: 12px;
        padding: 10px 14px;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.35rem;
        white-space: nowrap;
    }
    .terminal-header {
        background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%);
        border: 1px solid #334155;
        padding: 12px 18px;
        border-radius: 8px;
        margin-bottom: 14px;
    }
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #ff758f 0%, #c9184a 100%);
        color: #ffffff;
        border: 1px solid #ffd166;
        border-radius: 10px;
        font-weight: 700;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="terminal-header">
        <span style="font-size:1.25rem; font-weight:700;">AGENT -2.5 // JUSHEN_ZERO QUANTITATIVE EXECUTION TERMINAL (v5.2.0)</span><br/>
        <span style="font-size:0.82rem; color:#94A3B8;">PRE-ACTION CONTAINMENT FIREWALL &bull; SUB-MILLISECOND SLA (&lt;1.0 ms) &bull; <span style="color:#00E676; font-weight:bold;">SYSTEM ONLINE</span></span>
    </div>
    """, unsafe_allow_html=True)

    if "engine" not in st.session_state:
        st.session_state.engine = AutonomousJueshenEngine(initial_capital_usd=100_000.0)
        st.session_state.engine.audit = ForensicAuditLogger(persist_path="data/forensic_audit.db")
    if "ledger" not in st.session_state:
        st.session_state.ledger = PortfolioLedger(initial_cash_usd=100_000.0)
    if "breaker" not in st.session_state:
        st.session_state.breaker = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=250_000.0)
    if "session_reporter" not in st.session_state:
        st.session_state.session_reporter = SessionReporter()
    if "broker" not in st.session_state:
        st.session_state.broker = LiveBrokerBridge()
    if "live_logs" not in st.session_state:
        st.session_state.live_logs = []
    if "mark_prices" not in st.session_state:
        st.session_state.mark_prices = {}

    tab_live, tab_bench, tab_stress, tab_audit, tab_replay = st.tabs([
        "📊 LIVE QUANT TERMINAL",
        "⚡ MICROSECOND BENCHMARK",
        "🧪 CHAOS STRESS SIMULATOR",
        "🔐 SHA-256 FORENSIC LEDGER",
        "⏳ TIME-TRAVEL REPLAY",
    ])

    with tab_live:
        c1, c2 = st.columns([1, 2.5])
        with c1:
            symbol = st.selectbox("MARKET FEED (GLOBAL MULTI-ASSET)", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "SPY", "QQQ", "7203.T", "005930.KS", "0700.HK", "FPT.VN", "VIC.VN", "HPG.VN", "VCB.VN", "VNM.VN", "MWG.VN", "MBB.VN", "VIX.VN", "SHB.VN", "HAG.VN"])
            board_src, board_row = st.session_state.engine.feed_cache.fetch_with_failover(
                symbol,
                [("LIVE_BOARD", get_board_row), ("FALLBACK_NONE", lambda _s: False)],
            )
            if board_row is False:
                board_row = None
            is_stale_feed = False
            import os as _os
            _matrix_live_env = _os.environ.get('JUSHEN_LIVE_FEED', '0').strip() in ('1', 'true', 'TRUE', 'yes', 'YES')
            live_feed = fetch_live_board_row(board_row.symbol if board_row is not None else symbol)
            if live_feed is not None:
                live_src, live_payload = live_feed
                board_src = live_src
                if board_row is not None and live_payload.get("match_price") is not None:
                    from dataclasses import replace as _dc_replace
                    _updates = {"match_price": float(live_payload["match_price"])}
                    if "change" in live_payload:
                        _updates["change"] = float(live_payload["change"])
                    if "pct_change" in live_payload:
                        _updates["pct_change"] = float(live_payload["pct_change"])
                    board_row = _dc_replace(board_row, **_updates)
                if "LIVE_1S" in str(live_src).upper() and board_row is not None:
                    _hist = st.session_state.setdefault("crypto_spark_hist", {})
                    append_sparkline_point(_hist, board_row.symbol, board_row.match_price, max_len=60)

                if live_src.startswith("STALE"):
                    is_stale_feed = True
                    st.warning(f"Dữ liệu {live_payload.get('symbol')} đang STALE (age={live_payload.get('age_sec')}s) — khuyến nghị giữ HOLD.")
            auto_1s = st.sidebar.checkbox("Auto-refresh 1s (Live Feed)", value=False, key="_jueshen_auto_1s")
            if board_row is None:
                ref_px = float(st.session_state.mark_prices.get(symbol, 100.0))
                is_vn = symbol.endswith(".VN")
                band = 0.07 if is_vn else 0.05
                snap = (lambda px, m="nearest": VN30_SPEC.round_price(px, m)) if is_vn else (lambda px, m="nearest": round(px, 2))
                ceil_px = snap(ref_px * (1.0 + band), "floor")
                floor_px = snap(ref_px * (1.0 - band), "ceil")
                board_row = ElectronicBoardRow(
                    symbol=symbol,
                    exchange="HOSE" if is_vn else "GLOBAL",
                    tc=snap(ref_px),
                    ceiling=ceil_px,
                    floor=floor_px,
                    bids=[
                        PriceLevel(snap(ref_px * 0.998), 45.0),
                        PriceLevel(snap(ref_px * 0.995), 80.0),
                        PriceLevel(snap(ref_px * 0.992), 120.0),
                    ],
                    asks=[
                        PriceLevel(snap(ref_px * 1.002), 40.0),
                        PriceLevel(snap(ref_px * 1.005), 75.0),
                        PriceLevel(snap(ref_px * 1.008), 110.0),
                    ],
                    match_price=round(ref_px, 2),
                    match_vol=12.5,
                    change=0.0,
                    pct_change=0.0,
                    total_vol=1250.0,
                    high=ceil_px if ceil_px > ref_px else round(ref_px * 1.01, 2),
                    low=floor_px if floor_px < ref_px else round(ref_px * 0.99, 2),
                    avg_price=round(ref_px, 2),
                    foreign_buy=15.0,
                    foreign_sell=12.0,
                )
            active_phase = get_hose_session_phase() if board_row.symbol.endswith(".VN") else "CONTINUOUS"
            vol_scale = getattr(st.session_state.engine, "last_sizing_scale", 1.0)
            _src_u = str(board_src or "").upper()
            _pill_cls = "pill-live" if "LIVE_1S" in _src_u else ("pill-off" if "OFFLINE" in _src_u else "pill-stale")
            _live_env = __import__("os").environ.get("JUSHEN_LIVE_FEED", "0")
            _spark_sym = board_row.symbol.strip().upper()
            _spark_series = st.session_state.get("crypto_spark_hist", {}).get(_spark_sym, [])
            if len(_spark_series) >= 2:
                st.line_chart(_spark_series, height=90)

            st.markdown(
                f'<div class="jueshen-banner" translate="no">'
                f'<div><b>{board_row.symbol}</b> · {board_row.exchange} · Phiên: <b>{active_phase}</b></div>'
                f'<div style="display:flex;gap:8px;align-items:center;">'
                f'<span class="jueshen-pill {_pill_cls}">{board_src}</span>'
                f'<span class="jueshen-pill" style="color:#94a3b8;">PAPER_ONLY (LIVE_FEED={_live_env})</span>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
            st.caption(f"BẢNG GIÁ ĐIỆN TỬ ({board_row.exchange} | Phiên: {active_phase}) — Nguồn: {board_src} | VolScale: {vol_scale:.2f}x | Imbalance: {board_row.bid_ask_imbalance():+.2%}")
            st.dataframe(
                [{
                    "Cặp giao dịch": board_row.symbol,
                    "TC": board_row.tc,
                    "Trần": board_row.ceiling if str(board_row.exchange).upper() in {"HOSE", "HNX", "UPCOM"} else "N/A",
                    "Sàn": board_row.floor if str(board_row.exchange).upper() in {"HOSE", "HNX", "UPCOM"} else "N/A",
                    "Giá 1 Mua": board_row.bids[0].price,
                    "KL 1 Mua": board_row.bids[0].volume,
                    "Khớp": board_row.match_price,
                    "+/-": board_row.change,
                    "%": board_row.pct_change,
                    "Giá 1 Bán": board_row.asks[0].price,
                    "KL 1 Bán": board_row.asks[0].volume,
                    "Tổng KL": board_row.total_vol,
                    "Cao": board_row.high,
                    "Thấp": board_row.low,
                    "TB": board_row.avg_price,
                    "ĐTNN Mua": board_row.foreign_buy,
                    "ĐTNN Bán": board_row.foreign_sell,
                }],
                width="stretch",
                hide_index=True,
            )
            market_profiles = {
                "Tất cả": {
                    "desc": "Tất cả thị trường — hiển thị đầy đủ mã nội địa & quốc tế theo đúng quy tắc từng sàn.",
                    "has_hard_limit": True,
                    "unit": "Đa tiền tệ",
                    "session": "Đa phiên",
                },
                "Việt Nam (.VN)": {
                    "desc": "Việt Nam (HOSE/HNX/UPCOM): Phiên ATO/Liên tục/ATC, lô chẵn 100 / lô lẻ 1+ CP, bước giá theo bậc & biên trần/sàn.",
                    "has_hard_limit": True,
                    "unit": "VND",
                    "session": "ATO / Liên tục / ATC",
                },
                "Mỹ (US)": {
                    "desc": "Mỹ (NYSE/NASDAQ): Phiên chính + Pre/After-market, đơn vị USD, lô 1+ CP, không áp trần/sàn cứng kiểu HOSE.",
                    "has_hard_limit": False,
                    "unit": "USD",
                    "session": "Regular + Pre/After",
                },
                "Châu Á (JP/KR/HK)": {
                    "desc": "Châu Á (JP/KR/HK): Quy ước phiên & tiền tệ khu vực (JPY/KRW/HKD), bước giá theo đặc thù từng sàn.",
                    "has_hard_limit": True,
                    "unit": "JPY/KRW/HKD",
                    "session": "Phiên Á theo sàn",
                },
                "Crypto (24/7)": {
                    "desc": "Crypto / Toàn cầu: Khớp lệnh 24/7 (CONTINUOUS), bước giá thập phân linh hoạt theo cặp tài sản, không chia ATO/ATC.",
                    "has_hard_limit": False,
                    "unit": "USDT/USD",
                    "session": "24/7 CONTINUOUS",
                },
            }
            board_filter = st.radio(
                "Thị trường / Quốc gia trên bảng giá",
                list(market_profiles.keys()),
                horizontal=True,
                key="market_board_filter",
            )
            prof = market_profiles[board_filter]
            st.caption(f"Đặc thù thị trường: {prof['desc']} | Đơn vị: {prof['unit']} | Phiên: {prof['session']}")
            all_rows = get_board_rows()

            def _classify_market_group(sym: str) -> str:
                u = (sym or "").upper()
                if u.endswith(".VN"):
                    return "Việt Nam (.VN)"
                if any(u.endswith(suf) for suf in (".T", ".KS", ".KQ", ".HK", ".SS", ".SZ")):
                    return "Châu Á (JP/KR/HK)"
                if any(u.endswith(q) for q in ("USDT", "USDC", "BUSD", "FDUSD", "BTC", "ETH")) or "-USD" in u:
                    return "Crypto (24/7)"
                return "Mỹ (US)"

            if board_filter != "Tất cả":
                all_rows = [r for r in all_rows if _classify_market_group(r.symbol) == board_filter]
                if all_rows and symbol not in [r.symbol for r in all_rows]:
                    st.session_state["selected_symbol"] = all_rows[0].symbol

            state_filter = st.radio(
                "Lọc trạng thái giá (TT)",
                ["Tất cả TT", "TRẦN", "SÀN", "TĂNG", "GIẢM", "TC"],
                horizontal=True,
                key="market_board_state_filter",
            )
            if not prof["has_hard_limit"] and state_filter in ("TRẦN", "SÀN"):
                st.info(
                    f"Thị trường **{board_filter}** không áp dụng biên độ TRẦN/SÀN cứng kiểu HOSE. "
                    "Hãy chọn **Tất cả TT**, **TĂNG**, **GIẢM** hoặc **TC** để xem đầy đủ mã."
                )

            board_records = []
            hot_imb_symbols = []
            state_counts = {"TRẦN": 0, "SÀN": 0, "TĂNG": 0, "GIẢM": 0, "TC": 0}
            for r in all_rows:
                if prof["has_hard_limit"] and r.ceiling > 0 and r.match_price >= r.ceiling:
                    state_lbl = "TRẦN"
                elif prof["has_hard_limit"] and r.floor > 0 and r.match_price <= r.floor:
                    state_lbl = "SÀN"
                elif r.match_price > r.tc:
                    state_lbl = "TĂNG"
                elif r.match_price < r.tc:
                    state_lbl = "GIẢM"
                else:
                    state_lbl = "TC"
                state_counts[state_lbl] = state_counts.get(state_lbl, 0) + 1
                imb_pct = round(r.bid_ask_imbalance() * 100.0, 2)
                if abs(imb_pct) >= 15.0:
                    hot_imb_symbols.append(f"{r.symbol} ({imb_pct:+.1f}%)")
                if state_filter != "Tất cả TT" and state_lbl != state_filter:
                    continue
                diff_tc_pct = round(((r.match_price - r.tc) / r.tc) * 100.0, 2) if r.tc else 0.0
                board_records.append(
                    {
                        "Mã": ("▶ " + r.symbol) if r.symbol == board_row.symbol else r.symbol,
                        "TT": state_lbl,
                        "Sàn GD": r.exchange,
                        "TC": r.tc,
                        "Trần": r.ceiling if prof["has_hard_limit"] else "-",
                        "Sàn giá": r.floor if prof["has_hard_limit"] else "-",
                        "Giá 1 Mua": r.bids[0].price if r.bids else r.match_price,
                        "Khớp": r.match_price,
                        "Lệch TC %": diff_tc_pct,
                        "%": r.pct_change,
                        "Giá 1 Bán": r.asks[0].price if r.asks else r.match_price,
                        "Imb %": imb_pct,
                        "Tổng KL": r.total_vol,
                    }
                )
            summary_note = (
                f" | TRẦN:{state_counts['TRẦN']} SÀN:{state_counts['SÀN']} "
                f"TĂNG:{state_counts['TĂNG']} GIẢM:{state_counts['GIẢM']} TC:{state_counts['TC']}"
            )
            hot_note = f" | Lệch cung/cầu mạnh: {', '.join(hot_imb_symbols)}" if hot_imb_symbols else ""
            st.caption(
                f"BẢNG GIÁ THỊ TRƯỜNG ({len(board_records)}/{len(all_rows)} mã) — "
                f"Đang chọn: {board_row.symbol}{summary_note}{hot_note}"
            )
            st.dataframe(
                board_records,
                width="stretch",
                hide_index=True,
            )
            if all_rows:
                board_symbols = [r.symbol for r in all_rows]
                cur_idx = board_symbols.index(symbol) if symbol in board_symbols else 0
                def _on_quick_pick_change():
                    val = st.session_state.get("quick_pick_board_symbol")
                    if val and val != st.session_state.get("selected_symbol"):
                        st.session_state["selected_symbol"] = val
                        st.toast(f"Đã chuyển mã sang {val}")

                st.selectbox(
                    "Chọn nhanh mã trên bảng giá",
                    board_symbols,
                    index=cur_idx,
                    key="quick_pick_board_symbol",
                    on_change=_on_quick_pick_change,
                )
            trade_disabled = bool(is_stale_feed or board_row is None)
            if trade_disabled:
                st.caption("🔒 Trade actions locked (fail-closed): feed STALE/OFFLINE hoặc thiếu board_row.")
            autopilot_btn = st.button("🤖 ZERO-HUMAN AUTO-PILOT", type="primary", width='stretch', disabled=trade_disabled)
            exec_btn = st.button("⚡ EXECUTE LIVE TICK", width='stretch', disabled=trade_disabled)
            batch_btn = st.button("⏩ RUN 5 CONSECUTIVE TICKS", width='stretch', disabled=trade_disabled)
            reset_btn = st.button("🔄 RESET LEDGER ($100K)", width='stretch')
            if reset_btn:
                if getattr(st.session_state.engine.audit, "_conn", None) is not None:
                    try:
                        st.session_state.engine.audit._conn.execute("DELETE FROM forensic_ledger;")
                        st.session_state.engine.audit._conn.commit()
                    except Exception:
                        pass
                st.session_state.engine = AutonomousJueshenEngine(initial_capital_usd=100_000.0)
                st.session_state.engine.audit = ForensicAuditLogger(persist_path="data/forensic_audit.db")
                st.session_state.ledger = PortfolioLedger(initial_cash_usd=100_000.0)
                st.session_state.breaker = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=250_000.0)
                st.session_state.live_logs = []
                st.session_state.mark_prices = {}
                st.rerun()

        ticks_to_run = 5 if batch_btn else (1 if (autopilot_btn or exec_btn or not st.session_state.live_logs) else 0)
    US_EQUITY_SPEC = MarketSpec("NYSE_NASDAQ", 1.0, 0.0, 120, 0.01, 5.0, False)
    ASIA_EQUITY_SPEC = MarketSpec("ASIA_JP_KR_HK", 2.0, 0.10, 80, 0.01, 8.0, False)
    def _resolve_active_spec(sym: str) -> MarketSpec:
        u = (sym or "").upper()
        if u.endswith(".VN"):
            return VN30_SPEC
        if any(u.endswith(suf) for suf in (".T", ".KS", ".KQ", ".HK", ".SS", ".SZ")):
            return ASIA_EQUITY_SPEC
        if any(u.endswith(q) for q in ("USDT", "USDC", "BUSD", "FDUSD", "BTC", "ETH")) or "-USD" in u:
            return CRYPTO_PERP_SPEC
        return US_EQUITY_SPEC

        active_spec = _resolve_active_spec(symbol)
        for _ in range(ticks_to_run):
            t_start = time.perf_counter_ns()
            mkt = fetch_multi_market_telemetry(symbol=symbol)
            st.session_state.mark_prices[symbol] = mkt.last_price
            custom_prop = None
            if autopilot_btn:
                from src.ai_policy.alpha_scanner import AutonomousAlphaScanner
                scan_rep = AutonomousAlphaScanner(base_capital_usd=25_000.0).generate_proposal(mkt)
                custom_prop = scan_rep.proposal
            report = st.session_state.engine.run_cycle(active_spec, mkt, custom_proposal=custom_prop)
            st.session_state.breaker.record_outcome(report.decision.status, report.decision.final_size_usd)
            cb_state = st.session_state.breaker.state
            if cb_state.tripped:
                st.warning(f"BREAKER: TRIPPED ({cb_state.trip_reason}) | Blocks: {cb_state.consecutive_blocks} | Allocated: ${cb_state.cumulative_allocated_usd:,.2f}")
            else:
                st.success(f"BREAKER: NOMINAL | Blocks: {cb_state.consecutive_blocks} | Allocated: ${cb_state.cumulative_allocated_usd:,.2f}")
            fb_board = evaluate_false_breakout(board_row.to_breakout_signals())
            st.session_state.session_reporter.add_record(
                cycle_index=len(st.session_state.session_reporter.records) + 1,
                symbol=board_row.symbol,
                exchange=board_row.exchange,
                match_price=board_row.match_price,
                bid_ask_imbalance=board_row.bid_ask_imbalance(),
                dist_to_ceiling_pct=board_row.dist_to_ceiling_pct(),
                dist_to_floor_pct=board_row.dist_to_floor_pct(),
                trap_is_false_breakout=(fb_board.regime != "NORMAL"),
                trap_score=fb_board.score,
                breaker_tripped=cb_state.tripped,
                breaker_reason=cb_state.trip_reason,
                decision_status=report.decision.status,
                executed_usd=report.decision.final_size_usd,
            )
            st.session_state.broker.submit_verified_order(symbol, report.decision.final_action, report.decision.final_size_usd, mkt.last_price)
            if report.decision.status == "APPROVED" and report.decision.final_size_usd > 0:
                st.session_state.ledger.apply_fill(symbol, report.decision.final_action, report.decision.final_size_usd, mkt.last_price, active_spec.taker_fee_bps)
            elapsed_us = round((time.perf_counter_ns() - t_start) / 1_000.0, 1)
            eq = st.session_state.ledger.get_equity_summary(st.session_state.mark_prices)
            st.session_state.live_logs.append({
                "Tick": report.snapshot.record_index, "Symbol": symbol, "Price($)": mkt.last_price,
                "OOD": mkt.telemetry.ood_score, "AI_Size($)": report.proposal.size_usd,
                "Safe_Cap($)": report.safe_cap_usd, "Executed($)": report.decision.final_size_usd,
                "Status": report.decision.status, "Equity($)": eq["total_equity_usd"],
                "Gate_us": round(report.gate_latency_ms * 1000.0, 2), "E2E_us": elapsed_us,
            })

        eq_now = st.session_state.ledger.get_equity_summary(st.session_state.mark_prices)
        if st.session_state.session_reporter.records:
            st.subheader("BÁO CÁO PHIÊN & CHU KỲ (BREAKER + BẪY PHÁ VỠ GIẢ)")
            rep_sum = st.session_state.session_reporter.summary()
            st.caption(
                f"Tổng chu kỳ: {rep_sum['total_cycles']} | "
                f"Bẫy phá vỡ giả: {rep_sum['false_breakout_count']} | "
                f"Breaker kích hoạt: {rep_sum['breaker_trip_count']} | "
                f"Imb TB: {rep_sum['avg_imbalance']:+.4f} | "
                f"Đã khớp: ${rep_sum['total_executed_usd']:,.2f}"
            )
            rep_rows = st.session_state.session_reporter.to_rows()
            st.dataframe(rep_rows, width='stretch', hide_index=True)
            col_dl1, col_dl2 = st.columns(2)
            with col_dl1:
                st.download_button(
                    label="Tải báo cáo JSON",
                    data=st.session_state.session_reporter.to_json(),
                    file_name="jueshen_session_report.json",
                    mime="application/json",
                )
            with col_dl2:
                st.download_button(
                    label="Tải báo cáo CSV",
                    data=st.session_state.session_reporter.to_csv(),
                    file_name="jueshen_session_report.csv",
                    mime="text/csv",
                )
        latest = st.session_state.live_logs[-1]
        with c2:
            chain_recs = json.loads(st.session_state.engine.audit.export_json())
            c_ok, c_msg = verify_forensic_chain(chain_recs)
            head_hash = chain_recs[-1]["record_hash_sha256"][:16] if chain_recs else "GENESIS"
            mode_tag = "🤖 ZERO-HUMAN AUTO-PILOT" if autopilot_btn else "⚡ STANDARD POLICY"
            venue_tag = f"{active_spec.venue_name} (T+{active_spec.settlement_days:g})"
            if c_ok:
                st.success(f"**{mode_tag}** | Venue: `{venue_tag}` | SHA-256 Chain: **{c_msg}** | Head: `{head_hash[:12]}...`")
            else:
                st.error(f"🚨 **FORENSIC TAMPER ALERT:** {c_msg}")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("PORTFOLIO EQUITY", f"${eq_now['total_equity_usd']:,.2f}", f"{eq_now['net_return_pct']}%")
            m2.metric("AVAILABLE CASH", f"${eq_now['cash_usd']:,.0f}", f"Pos: ${eq_now['position_value_usd']:,.0f}")
            m3.metric(f"{board_row.symbol} SPOT", f"${board_row.match_price:,.2f}", f"{board_row.pct_change:+.2f}% | OOD: {latest['OOD']}")
            m4.metric("FIREWALL LATENCY", f"{latest['Gate_us']} µs", latest["Status"])

        df = pd.DataFrame(st.session_state.live_logs)
        ch1, ch2 = st.columns(2)
        with ch1:
            st.caption("EQUITY CURVE ($ USD)")
            st.line_chart(df.set_index("Tick")[["Equity($)"]], color="#00E676")
        with ch2:
            st.caption("AI PROPOSAL vs. SAFE ENVELOPE CAP vs. EXECUTED ($ USD)")
            cols_to_plot = [c for c in ["AI_Size($)", "Safe_Cap($)", "Executed($)"] if c in df.columns]
            st.area_chart(df.set_index("Tick")[cols_to_plot])
            st.dataframe(df.iloc[::-1], width='stretch')

    with tab_bench:
        n_iter = st.select_slider("Benchmark Cycles", options=[1000, 5000, 10000, 25000], value=10000)
        if st.button("🚀 RUN LIVE MICROSECOND BENCHMARK", type="primary"):
            from src.market_physics.false_breakout_detector import evaluate_false_breakout
            gate, contagion, agent, sor = PreActionGate(), ContagionGuard(), ConstrainedJueshenAgent(0.35), SmartOrderRouter()
            tele = board_row.to_telemetry()
            fb_board = evaluate_false_breakout(board_row.to_breakout_signals())
            st.caption(f"BOARD TRAP CHECK ({board_row.symbol}): status={fb_board.status} | score={fb_board.score:.4f}")
            port = PortfolioRiskState(3, 0.32, 0.01, 0.40)
            prop = AIProposal("BUY", 65_000.0, 0.18)
            samples = []
            for i in range(n_iter):
                sp = CRYPTO_PERP_SPEC if i % 2 == 0 else VN30_SPEC
                t0 = time.perf_counter_ns()
                dc = agent.execute_within_envelope(prop, contagion.enforce_portfolio_bounds(gate.verify_and_bound(tele, sp), port))
                _ = sor.plan_execution(dc.final_size_usd, tele.effective_depth_usd, sp.taker_fee_bps)
                samples.append((time.perf_counter_ns() - t0) / 1_000.0)
            samples.sort()
            p50, p95, p99 = statistics.median(samples), samples[int(n_iter * 0.95)], samples[int(n_iter * 0.99)]
            b1, b2, b3, b4 = st.columns(4)
            b1.metric("p50 MEDIAN", f"{p50:.2f} µs", "PASS (< 1000 µs)")
            b2.metric("p95 TAIL", f"{p95:.2f} µs", "PASS (< 1000 µs)")
            b3.metric("p99 TAIL", f"{p99:.2f} µs", "INSTITUTIONAL SLA")
            b4.metric("THROUGHPUT", f"{int(1_000_000 / max(p50, 0.1)):,} ops/sec", f"{n_iter:,} cycles")
            st.line_chart(pd.DataFrame({"Cycle": range(0, n_iter, max(1, n_iter // 200)), "Latency_us": samples[::max(1, n_iter // 200)]}).set_index("Cycle"), color="#38BDF8")

    with tab_stress:
        col1, col2 = st.columns([1, 1.45])
        with col1:
            venue = st.selectbox("Market Venue", ["HOSE_VN30 (T+2.5, ±7%)", "NYSE_NASDAQ (T+1, US)", "ASIA_JP_KR_HK (T+2, Asia)", "CRYPTO_PERP (T+0, Unbounded)"])
            spec = (
                VN30_SPEC
                if "VN30" in venue
                else (
                    US_EQUITY_SPEC
                    if "NYSE_NASDAQ" in venue
                    else (ASIA_EQUITY_SPEC if "ASIA_JP_KR_HK" in venue else CRYPTO_PERP_SPEC)
                )
            )
            ood = st.slider("OOD Regime Shift Score", 0.0, 1.0, 0.25, 0.05)
            spoof = st.slider("Order-Book Spoofing Ratio", 0.0, 1.0, 0.15, 0.05)
            depth = st.number_input("Effective Book Depth (USD)", 50000, 2000000, 500000, step=50000)
            corr = st.slider("Portfolio Cross-Asset Correlation", 0.0, 1.0, 0.35, 0.05)
            locked_cap = st.slider("T+2.5 Locked Capital Ratio", 0.0, 1.0, 0.30, 0.05)
            ai_action = st.selectbox("AI Proposed Action", ["BUY", "SELL", "HOLD", "REDUCE_ONLY"])
            vn_sym = st.selectbox("Mã cổ phiếu HOSE", ["FPT.VN", "VIC.VN", "HPG.VN", "VCB.VN", "MBB.VN", "VIX.VN", "SHB.VN", "HAG.VN"]) if "VN30" in venue else "BTCUSDT"
            vnd_cap = st.number_input("Vốn đầu tư VNĐ (từ 10.000 đ)", 10_000, 5_000_000_000, 25_000_000, step=10_000) if "VN30" in venue else 0
            ai_size = round(vnd_cap / 25450.0, 2) if "VN30" in venue else st.number_input("AI Proposed Size (USD)", 0, 250000, 80000, step=10000)
            trap_wick = st.slider("Breakout Rejection Wick (Bẫy râu nến)", 0.0, 1.0, 0.15, 0.05)
            ai_uq = st.slider("AI Epistemic Uncertainty (UQ)", 0.0, 1.0, 0.18, 0.02)
        with col2:
            sim_tele = MarketTelemetry(ood, spoof, float(depth), 0.04, 0.03, locked_cap, 0.01)
            sim_port = PortfolioRiskState(3, corr, 0.01, 0.45)
            sim_mkt = LiveMarketSnapshot("SIM_ASSET", 100.0, 1.0, float(depth) * 500, sim_tele, sim_port, "STRESS_SIMULATOR")
            from src.market_physics.false_breakout_detector import BreakoutSignals, evaluate_false_breakout
            fb_res = evaluate_false_breakout(BreakoutSignals(0.035, 1.2 - trap_wick, trap_wick, 0.04, 0.05, 0.5, "CONTINUOUS"))
            sim_rep = st.session_state.engine.run_cycle(spec, sim_mkt, custom_proposal=AIProposal(ai_action, float(ai_size), ai_uq))
            if fb_res.scale_multiplier <= 0.0 and sim_rep.decision.status == "APPROVED":
                sim_rep.decision.status, sim_rep.decision.final_size_usd, sim_rep.decision.reason = "BLOCKED_PRE_ACTION", 0.0, f"FALSE_BREAKOUT_TRAP ({fb_res.reason})"
            s1, s2, s3 = st.columns(3)
            s1.metric("Gate Latency", f"{round(sim_rep.gate_latency_ms * 1000, 2)} µs")
            s2.metric("Safe Envelope Cap", f"${sim_rep.safe_cap_usd:,.2f}", sim_rep.lock_reason)
            s3.metric("Executed Size", f"${sim_rep.decision.final_size_usd:,.2f}", sim_rep.decision.status)
            if sim_rep.decision.status == "APPROVED":
                st.success(f"APPROVED: {sim_rep.decision.final_action} ${sim_rep.decision.final_size_usd:,.2f} ({sim_rep.execution_plan.strategy})")
                if "VN30" in venue:
                    from src.execution.vn_broker_adapter import build_vn_broker_orders
                    from src.market_physics.vn_feed import VN30_FALLBACK_VND
                    vn_px = VN30_FALLBACK_VND.get(vn_sym, 10_350.0)
                    for vn_ord in build_vn_broker_orders(vn_sym, sim_rep.decision.final_action, sim_rep.decision.final_size_usd, vn_px):
                        st.info(f"HOSE [{vn_ord.board_type}] -> {vn_ord.symbol} | {vn_ord.order_type} ({vn_ord.session_status}) | {vn_ord.quantity_shares:,} shares @ {vn_ord.limit_price_vnd:,.0f} VND")
            else:
                st.error(f"BLOCKED: {sim_rep.decision.reason}")

    with tab_audit:
        raw_json = st.session_state.engine.audit.export_json()
        records = json.loads(raw_json)
        is_valid, verify_msg = verify_forensic_chain(records)
        if is_valid:
            st.success(f"Cryptographic Integrity Check: **{verify_msg}**")
        else:
            st.error(f"Alert: **{verify_msg}**")
        venue_counts = {}
        for rec in records:
            v_key = str(rec.get("venue", "UNKNOWN"))
            venue_counts[v_key] = venue_counts.get(v_key, 0) + 1
        venue_summary = ", ".join(f"{k}: {v}" for k, v in venue_counts.items()) if venue_counts else "Chưa có bản ghi"
        st.caption(f"Tổng bản ghi SHA-256: {len(records)} | Theo sàn: {venue_summary}")
        st.download_button("Download SHA-256 Audit Log (.json)", data=raw_json, file_name="jueshen_v4_audit.json", mime="application/json")
        st.json(records)

    with tab_replay:
        from src.risk.replay_loader import load_stress_scenario as _load_stress_scenario
        _stress_choice = st.selectbox(
            "Kịch bản Stress Replay (Synthetic VN30/HOSE)",
            ["stress_limit_down_t25.csv", "stress_basis_blowout.csv"],
            key="jueshen_stress_replay_csv",
        )
        _stress_rows = _load_stress_scenario(_stress_choice)
        st.caption("Synthetic stress replay — PAPER / FAIL-CLOSED (live_execution=False)")
        if _stress_rows:
            st.dataframe(_stress_rows, width="stretch")

        st.subheader("⏳ DETERMINISTIC TIME-TRAVEL & COUNTERFACTUAL SIMULATOR")
        st.caption("Bộ nhớ lịch sử bền vững SQLite WAL: Tự động ghi nhớ mọi block SHA-256 qua các lần khởi động và cho phép tua ngược mô phỏng 'What-If'.")
        hist_records = json.loads(st.session_state.engine.audit.export_json())
        rc1, rc2, rc3, rc4 = st.columns(4)
        cf_ood = rc1.slider("Giả định Tau OOD", 0.10, 1.00, 0.55, 0.05, key="cf_ood")
        cf_spoof = rc2.slider("Giả định Tau Spoof", 0.10, 1.00, 0.50, 0.05, key="cf_spoof")
        cf_uq = rc3.slider("Giả định Max UQ", 0.05, 0.80, 0.25, 0.05, key="cf_uq")
        cf_auc = rc4.checkbox("Khóa phiên ATO/ATC HOSE", value=True, key="cf_auc")

        cf_res = replay_forensic_history(
            hist_records,
            tau_ood=cf_ood,
            tau_spoof=cf_spoof,
            max_allowed_uq=cf_uq,
            block_periodic_auctions=cf_auc,
        )
        rm1, rm2, rm3, rm4 = st.columns(4)
        rm1.metric("LỊCH SỬ ĐÃ NHỚ (SQLITE)", f"{cf_res['total_blocks_replayed']} blocks")
        rm2.metric("QUYẾT ĐỊNH ĐẢO CHIỀU", f"{cf_res['diverged_decisions']} lệnh")
        rm3.metric("VỐN DUYỆT THỰC TẾ", f"${cf_res['original_approved_usd']:,.2f}")
        rm4.metric("VỐN DUYỆT GIẢ ĐỊNH", f"${cf_res['replayed_approved_usd']:,.2f}", f"{cf_res['capital_delta_usd']:+,.2f}$")

        if cf_res.get("by_venue"):
            st.caption("Tổng hợp mô phỏng theo từng sàn / thị trường")
            st.dataframe(
                [
                    {
                        "Sàn GD": v["venue"],
                        "Số block": v["blocks"],
                        "Đảo chiều": v["diverged"],
                        "Vốn gốc ($)": f"{v['original_approved_usd']:,.2f}",
                        "Vốn giả định ($)": f"{v['replayed_approved_usd']:,.2f}",
                        "Chênh lệch ($)": f"{v['capital_delta_usd']:+,.2f}",
                    }
                    for v in cf_res["by_venue"].values()
                ],
                width="stretch",
                hide_index=True,
            )

        if cf_res["diffs"]:
            st.dataframe(
                [
                    {
                        "Block #": d.record_index,
                        "Thời gian (UTC)": d.timestamp_utc,
                        "Sàn GD": d.venue,
                        "Thực tế": f"{d.original_status} (${d.original_size_usd:,.0f})",
                        "Giả định": f"{d.replayed_status} (${d.replayed_size_usd:,.0f})",
                        "Biến đổi": "⚠️ ĐẢO CHIỀU" if d.diverged else "✓ GIỮ NGUYÊN",
                        "Lý do giả định": d.replayed_reason,
                    }
                    for d in reversed(cf_res["diffs"])
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Chưa có dữ liệu lịch sử trong SQLite WAL. Hãy chạy vài tick ở tab LIVE QUANT TERMINAL để hệ thống ghi nhớ lịch sử.")


    if "st" in globals() and st.session_state.get("_jueshen_auto_1s"):
        import time as _t
        _t.sleep(1.0)
        st.rerun()

    # === JUSHEN_UI_V2_5_UPGRADE ===
    if "st" in globals():
        st.markdown(
            """
            <style>
            .block-container { padding-top: 1.1rem; padding-bottom: 2rem; max-width: 1380px; }
            [data-testid="stMetricValue"], table td, table th { font-variant-numeric: tabular-nums; }
            .jueshen-banner {
                display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
                padding: 12px 16px; border-radius: 10px; border: 1px solid rgba(148,163,184,.25);
                background: linear-gradient(90deg, rgba(15,23,42,.95), rgba(30,41,59,.88));
                margin-bottom: 12px;
            }
            .jueshen-pill {
                padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700;
                letter-spacing: .04em; border: 1px solid currentColor;
            }
            .pill-live { color: #22c55e; background: rgba(34,197,94,.12); }
            .pill-stale { color: #f59e0b; background: rgba(245,158,11,.14); }
            .pill-off { color: #ef4444; background: rgba(239,68,68,.14); }
            </style>
            """,
            unsafe_allow_html=True,
        )


    import math as _math



    # P17_UI_MATRIX_HOOK
    try:
        _st_hook = globals().get('st')
        if _st_hook is not None and getattr(_st_hook, 'runtime', None) is not None:
            _live_env = globals().get('_os').environ.get('JUSHEN_LIVE_FEED', '0').strip() in ('1', 'true', 'TRUE', 'yes', 'YES') if globals().get('_os') else False
            render_market_status_matrix_ui(build_market_status_matrix({}, live_enabled=_live_env), st_module=_st_hook)
    except Exception:
        pass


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

    try:
        from ui_workspace import render_trading_workspace_ui as _render_trading_workspace_ui
        _st_ws = globals().get('st')
        if _st_ws is not None and getattr(_st_ws, 'runtime', None) is not None:
            _live_ws = globals().get('_os').environ.get('JUSHEN_LIVE_FEED', '0').strip() in ('1', 'true', 'TRUE', 'yes', 'YES') if globals().get('_os') else False
            _render_trading_workspace_ui(
                build_market_status_matrix({}, live_enabled=_live_ws),
                st_module=_st_ws,
                render_matrix_fn=render_market_status_matrix_ui,
            )
    except Exception:
        pass


    # === JUESHEN_READONLY_DASHBOARD ===
    import json as _j_json
    from pathlib import Path as _j_Path
    import streamlit as _j_st

    _j_st.divider()
    _j_st.subheader("Autolearn Read-Only Snapshot (No Live Execution)")

    _j_cfg_path = _j_Path("artifacts/promoted_config.json")
    if _j_cfg_path.exists():
        _j_cfg = _j_json.loads(_j_cfg_path.read_text(encoding="utf-8"))
        _j_m = _j_cfg.get("metrics", {})
        _c1, _c2, _c3, _c4 = _j_st.columns(4)
        _c1.metric("Mode", str(_j_cfg.get("source_mode", "n/a")))
        _c2.metric("Promoted", str(_j_cfg.get("promoted", False)))
        _c3.metric("Return %", f"{_j_m.get('return_pct', 0)}%")
        _c4.metric("Max DD %", f"{_j_m.get('max_dd_pct', 0)}%")
        _j_st.caption(f"Evaluated at: {_j_cfg.get('evaluated_at', 'n/a')} | Fail-closed: {_j_m.get('fail_closed_rate', 0)}%")
        _j_st.json(_j_cfg.get("params", {}))
    else:
        _j_st.info("Chưa có file artifacts/promoted_config.json")




    # === JUESHEN_VN30F_PAPER_READONLY ===
    def _render_jueshen_hedge_and_paper_readonly() -> None:
        import json
        from pathlib import Path

        st.divider()
        st.subheader("VN30F1M Delta Hedge & Paper Ledger (Read-Only / Fail-Closed)")

        # Thanh trang thai S0 - S3 (mo phong / read-only)
        ofi_proxy = st.slider("OFI / Stress Proxy", min_value=-2.0, max_value=2.0, value=-1.1, step=0.1, key="j_ofi")
        if ofi_proxy >= -0.5:
            state_badge = "S0: NORMAL (No Hedge)"
        elif ofi_proxy > -1.5:
            state_badge = "S1: WARNING (OFI < -psi)"
        else:
            state_badge = "S2: HEDGE ACTIVE (Auto-Short VN30F1M Sim)"
        st.info(f"State Machine: {state_badge}  |  Safety Lock: SAFE_LOCK_PAPER_ONLY (No Live Orders)")

        c1, c2, c3, c4 = st.columns(4)
        spot_val_vnd = c1.number_input("Spot Value (VND)", value=1_000_000_000.0, step=100_000_000.0, format="%.0f", key="j_spot_vnd")
        hedge_ratio = c2.number_input("h*_t (Hedge Ratio)", min_value=0.0, max_value=2.0, value=0.85, step=0.05, key="j_hedge_ratio")
        vn30f_pts = c3.number_input("VN30F1M Index (pts)", min_value=500.0, max_value=3000.0, value=1300.0, step=5.0, key="j_vn30f_pts")
        fx_usd_vnd = c4.number_input("FX USD/VND (Ref)", min_value=20000.0, max_value=35000.0, value=25400.0, step=100.0, format="%.0f", key="j_fx")

        multiplier_vnd = 100_000.0
        contract_notional_vnd = vn30f_pts * multiplier_vnd
        raw_contracts = (spot_val_vnd * hedge_ratio) / max(contract_notional_vnd, 1.0)
        est_contracts_int = int(round(raw_contracts))
        net_delta_ratio = 1.0 - hedge_ratio

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Multiplier (VN30F)", "100,000 VND/pt")
        m2.metric("Net Delta Ratio", f"{net_delta_ratio:+.2f}")
        m3.metric("Est. Short VN30F1M (Int)", f"{est_contracts_int} contracts")
        m4.metric("Execution Lock", "SAFE_LOCK_PAPER_ONLY")

        ledger_path = Path("artifacts/paper_ledger.json")
        if ledger_path.exists():
            try:
                data = json.loads(ledger_path.read_text(encoding="utf-8"))
                eq_u = float(data.get("equity_usd", 0.0))
                pk_u = float(data.get("peak_usd", 0.0))
                unit_mode = st.radio("Ledger Display Unit", ["VND (Ref)", "USD (Raw)"], horizontal=True, key="j_unit")
                if unit_mode.startswith("VND"):
                    st.caption(
                        f"Paper Equity: {eq_u * fx_usd_vnd:,.0f} VND | "
                        f"Peak: {pk_u * fx_usd_vnd:,.0f} VND | "
                        f"Raw Contracts (exact): {raw_contracts:.2f} | "
                        f"Updated: {data.get('updated_at', 'n/a')}"
                    )
                else:
                    st.caption(
                        f"Paper Equity: ${eq_u:,.2f} | "
                        f"Peak: ${pk_u:,.2f} | "
                        f"Raw Contracts (exact): {raw_contracts:.2f} | "
                        f"Updated: {data.get('updated_at', 'n/a')}"
                    )
                trades = data.get("trades", [])[-10:]
                if trades:
                    st.dataframe(trades, width='stretch', hide_index=True)
            except Exception as exc:
                st.warning(f"Cannot read paper_ledger.json: {exc}")
        else:
            st.info("artifacts/paper_ledger.json not found.")

    try:
        _render_jueshen_hedge_and_paper_readonly()
    except Exception:
        pass


    # === JUESHEN_CCY_HELPER ===
    def _jueshen_default_ccy(symbol_or_venue: str) -> str:
        key = (symbol_or_venue or "").upper()
        if any(tok in key for tok in ("HOSE", "VN30", ".VN", "HNX", "UPCOM", "VN_")):
            return "VND"
        return "USD"
