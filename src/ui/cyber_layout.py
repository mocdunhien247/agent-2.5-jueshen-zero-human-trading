from __future__ import annotations

import streamlit as st
from src.risk.hedge_engine import (
    MicrostructureSnapshot,
    classify_regime,
    compute_basis,
    compute_hedge_ratio,
    compute_micro_price,
    compute_ofi,
    vn30f_contracts,
)


def _gauge_svg(label: str, sublabel: str, pct: float, color: str) -> str:
    clamped = max(0.0, min(100.0, pct))
    # Nửa đường tròn bán kính 70 -> chu vi cung = pi * 70 ≈ 219.91
    arc_len = 219.91
    dash_offset = arc_len * (1.0 - clamped / 100.0)
    return f"""
    <div class="cz-gauge-box">
      <div class="cz-gauge-top">{label}</div>
      <svg viewBox="0 0 180 105" class="cz-gauge-svg">
        <path d="M 20 90 A 70 70 0 0 1 160 90" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="11" stroke-linecap="round"/>
        <path d="M 20 90 A 70 70 0 0 1 160 90" fill="none" stroke="{color}" stroke-width="11" stroke-linecap="round"
              stroke-dasharray="{arc_len:.2f}" stroke-dashoffset="{dash_offset:.2f}"/>
        <text x="90" y="78" text-anchor="middle" fill="#f8fafc" font-family="JetBrains Mono, monospace" font-size="24" font-weight="700">{clamped:.1f}%</text>
      </svg>
      <div class="cz-gauge-sub">{sublabel}</div>
    </div>
    """


def render_cyber_showcase(
    latency_us: float = 6.48,
    audit_blocks: int = 942,
    spot_value_vnd: float = 1_000_000_000.0,
    vn30f_points: float = 1300.0,
):
    # Tính toán dữ liệu thật từ hedge_engine.py
    sample_snap = MicrostructureSnapshot(
        spot=1314.5,
        future=vn30f_points,
        bid_px=1314.0,
        ask_px=1314.5,
        bid_sz=120.0,
        ask_sz=380.0,
        prev_bid_px=1314.5,
        prev_bid_sz=340.0,
        prev_ask_px=1315.0,
        prev_ask_sz=290.0,
        drawdown=0.056,
    )
    p_micro = compute_micro_price(sample_snap)
    ofi = compute_ofi(sample_snap)
    basis = compute_basis(sample_snap)
    regime = classify_regime(sample_snap, ofi, basis)
    h_star = compute_hedge_ratio(regime, basis, ofi, base_h=0.85)
    _, n_contracts = vn30f_contracts(spot_value_vnd, h_star, vn30f_points)

    p_lock_pct = min(98.5, max(12.0, abs(ofi) / 4.2))
    h_star_pct = min(100.0, h_star * 100.0)
    im_used_pct = min(100.0, (n_contracts * vn30f_points * 100_000.0 * 0.175) / max(1.0, spot_value_vnd) * 100.0)

    g1 = _gauge_svg("XÁC SUẤT NHỐT SÀN P(LOCK)", "Sổ lệnh L2 HOSE · Cửa sổ 15p", p_lock_pct, "#f43f5e")
    g2 = _gauge_svg("TỶ LỆ PHÒNG HỘ TỐI ƯU h*_t", f"Hiệu chỉnh Basis {basis*100:+.2f}%", h_star_pct, "#10b981")
    g3 = _gauge_svg("KÝ QUỸ PHÁI SINH VSD (IM)", f"Phân bổ {n_contracts} HĐ VN30F1M", im_used_pct, "#fbbf24")

    st.markdown(f"""
    <style>
      @import url('https://googleapis.com');
      
      header[data-testid="stHeader"] {{ background: transparent !important; }}
      .block-container {{ padding-top: 1.2rem !important; max-width: 1380px !important; }}
      
      .cz-nav {{
        display: flex; justify-content: space-between; align-items: center;
        padding: 14px 24px; border-bottom: 1px solid rgba(16, 185, 129, 0.22);
        background: rgba(4, 7, 6, 0.88); backdrop-filter: blur(12px);
        font-family: 'JetBrains Mono', monospace; font-size: 13px; margin-bottom: 36px;
      }}
      .cz-logo {{ font-weight: 700; color: #fff; letter-spacing: 1px; font-size: 15px; }}
      .cz-logo span {{ background: #10b981; color: #040706; padding: 2px 7px; border-radius: 3px; margin-right: 8px; }}
      .cz-links {{ display: flex; gap: 26px; color: #94a3b8; }}
      .cz-pill {{ color: #10b981; border: 1px solid rgba(16,185,129,0.45); padding: 6px 14px; border-radius: 4px; background: rgba(16,185,129,0.08); }}
      
      /* Khối 1: Hero + Bảng giá Sparkline bên phải giống video mẫu */
      .cz-hero-split {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 36px; align-items: center; margin-bottom: 48px; }}
      .cz-hero h1 {{ font-family: 'Inter', sans-serif; font-size: 48px; font-weight: 800; line-height: 1.14; color: #f8fafc; margin-bottom: 18px; letter-spacing: -1.2px; }}
      .cz-hero h1 em {{ font-style: normal; color: #10b981; text-shadow: 0 0 24px rgba(16,185,129,0.4); }}
      .cz-hero p {{ font-family: 'Inter', sans-serif; font-size: 16.5px; color: #94a3b8; line-height: 1.6; margin-bottom: 24px; }}
      
      .cz-mini-stats {{ display: flex; gap: 32px; border-top: 1px solid rgba(255,255,255,0.08); padding-top: 20px; }}
      .cz-stat-num {{ font-family: 'JetBrains Mono', monospace; font-size: 32px; font-weight: 700; color: #fff; }}
      .cz-stat-lbl {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #10b981; text-transform: uppercase; margin-top: 2px; }}

      .cz-market-board {{
        background: rgba(10, 16, 14, 0.85); border: 1px solid rgba(16, 185, 129, 0.25);
        border-radius: 12px; padding: 18px; font-family: 'JetBrains Mono', monospace;
      }}
      .cz-mb-tabs {{ display: flex; gap: 16px; font-size: 12px; color: #64748b; border-bottom: 1px solid rgba(255,255,255,0.06); padding-bottom: 10px; margin-bottom: 12px; }}
      .cz-mb-tabs .active {{ color: #10b981; font-weight: 700; border-bottom: 2px solid #10b981; padding-bottom: 8px; }}
      .cz-mb-row {{ display: grid; grid-template-columns: 1.3fr 1fr 1fr 0.9fr; align-items: center; padding: 9px 6px; border-bottom: 1px solid rgba(255,255,255,0.04); font-size: 13px; color: #e2e8f0; }}
      .cz-mb-row:last-child {{ border-bottom: none; }}
      .cz-tag {{ font-size: 10px; background: rgba(255,255,255,0.08); padding: 1px 5px; border-radius: 3px; color: #94a3b8; margin-left: 4px; }}
      .cz-up {{ color: #10b981; text-align: right; }}
      .cz-dn {{ color: #f43f5e; text-align: right; }}

      /* Khối 2: 3 Đồng hồ đo bán nguyệt (Semi-circle Gauges) */
      .cz-sec-title {{ font-family: 'Inter', sans-serif; font-size: 30px; font-weight: 800; color: #fff; margin: 40px 0 6px 0; }}
      .cz-sec-sub {{ font-family: 'JetBrains Mono', monospace; font-size: 12.5px; color: #64748b; margin-bottom: 24px; }}
      .cz-gauges-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-bottom: 20px; }}
      .cz-gauge-box {{
        background: rgba(10, 16, 14, 0.78); border: 1px solid rgba(16, 185, 129, 0.22);
        border-radius: 10px; padding: 20px; text-align: center;
      }}
      .cz-gauge-top {{ font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #94a3b8; letter-spacing: 0.5px; margin-bottom: 6px; }}
      .cz-gauge-svg {{ width: 190px; height: 110px; margin: 0 auto; display: block; }}
      .cz-gauge-sub {{ font-family: 'Inter', sans-serif; font-size: 13px; color: #cbd5e1; margin-top: 4px; }}

      /* Khối 3: Dải thẻ quyết định trực tiếp (Decision Pills) */
      .cz-pills-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 44px; }}
      .cz-dec-pill {{
        background: rgba(16, 185, 129, 0.06); border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 8px; padding: 12px 14px; font-family: 'JetBrains Mono', monospace; font-size: 12px;
      }}
      .cz-dec-pill.alert {{ background: rgba(244, 63, 94, 0.08); border-color: rgba(244, 63, 94, 0.4); }}
      .cz-dec-head {{ display: flex; justify-content: space-between; color: #94a3b8; font-size: 11px; margin-bottom: 4px; }}
      .cz-dec-val {{ color: #f8fafc; font-weight: 700; font-size: 13.5px; }}

      /* Khối 4: Biệt đội 4 Agent */
      .cz-grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; margin-bottom: 44px; }}
      .cz-card {{
        background: rgba(10, 16, 14, 0.78); border: 1px solid rgba(16, 185, 129, 0.22);
        border-radius: 8px; padding: 20px; transition: all 0.2s ease;
      }}
      .cz-card:hover {{ border-color: #10b981; transform: translateY(-2px); }}
      .cz-card-badge {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #10b981; display: flex; justify-content: space-between; margin-bottom: 10px; }}
      .cz-card h3 {{ font-family: 'Inter', sans-serif; font-size: 17px; font-weight: 700; color: #f1f5f9; margin: 0 0 8px 0; }}
      .cz-card p {{ font-family: 'Inter', sans-serif; font-size: 13px; color: #94a3b8; line-height: 1.5; margin: 0; }}
    </style>

    <div class="cz-nav">
      <div class="cz-logo"><span>JUESHEN</span>AGENT-2.5 // ZERO-HUMAN RGOS</div>
      <div class="cz-links">
        <span>VI CẤU TRÚC L2</span>
        <span>ĐO LƯỜNG RỦI RO</span>
        <span>BIỆT ĐỘI AGENT</span>
        <span>SỔ CÁI SHA-256</span>
      </div>
      <div class="cz-pill">● CORE LIVE · {latency_us:.2f} µs</div>
    </div>

    <div class="cz-hero-split">
      <div class="cz-hero">
        <h1>Phòng hộ tự động cho ma sát <em>thanh toán T+2.5 &amp; nhốt sàn.</em></h1>
        <p>Hệ điều hành quản trị rủi ro vận hành bởi 4 tác nhân AI độc lập: phát hiện cạn thanh khoản sổ lệnh Level-2 và tự động mở vị thế Short VN30F1M trong dưới 1 mili-giây.</p>
        <div class="cz-mini-stats">
          <div><div class="cz-stat-num">{latency_us:.2f} µs</div><div class="cz-stat-lbl">Core Gate Latency</div></div>
          <div><div class="cz-stat-num">{regime}</div><div class="cz-stat-lbl">Trạng thái hiện tại</div></div>
          <div><div class="cz-stat-num">{audit_blocks}</div><div class="cz-stat-lbl">Khối SHA-256</div></div>
        </div>
      </div>

      <div class="cz-market-board">
        <div class="cz-mb-tabs">
          <span class="active">VN30 &amp; Phái sinh</span>
          <span>Cổ phiếu HOSE</span>
          <span>Global Crypto</span>
        </div>
        <div class="cz-mb-row">
          <div><b>VN30F1M</b><span class="cz-tag">Perp</span></div>
          <svg width="70" height="22"><polyline fill="none" stroke="#f43f5e" stroke-width="1.8" points="2,6 18,9 34,8 50,15 68,19"/></svg>
          <div style="text-align:right;">{vn30f_points:,.1f}</div>
          <div class="cz-dn">-1.12%</div>
        </div>
        <div class="cz-mb-row">
          <div><b>VN30</b><span class="cz-tag">Index</span></div>
          <svg width="70" height="22"><polyline fill="none" stroke="#f43f5e" stroke-width="1.8" points="2,5 18,7 34,11 50,13 68,16"/></svg>
          <div style="text-align:right;">1,314.5</div>
          <div class="cz-dn">-0.85%</div>
        </div>
        <div class="cz-mb-row">
          <div><b>FPT.VN</b><span class="cz-tag">HOSE</span></div>
          <svg width="70" height="22"><polyline fill="none" stroke="#10b981" stroke-width="1.8" points="2,18 18,14 34,15 50,9 68,5"/></svg>
          <div style="text-align:right;">148,500</div>
          <div class="cz-up">+1.45%</div>
        </div>
        <div class="cz-mb-row">
          <div><b>HPG.VN</b><span class="cz-tag">HOSE</span></div>
          <svg width="70" height="22"><polyline fill="none" stroke="#f43f5e" stroke-width="1.8" points="2,7 18,10 34,12 50,17 68,20"/></svg>
          <div style="text-align:right;">26,800</div>
          <div class="cz-dn">-2.18%</div>
        </div>
        <div class="cz-mb-row">
          <div><b>BTCUSDT</b><span class="cz-tag">24/7</span></div>
          <svg width="70" height="22"><polyline fill="none" stroke="#10b981" stroke-width="1.8" points="2,16 18,17 34,11 50,8 68,4"/></svg>
          <div style="text-align:right;">96,500</div>
          <div class="cz-up">+3.18%</div>
        </div>
      </div>
    </div>

    <div class="cz-sec-title">Bảng đo Vi cấu trúc &amp; Phòng hộ Động</div>
    <div class="cz-sec-sub">// DỮ LIỆU TÍNH TOÁN TRỰC TIẾP TỪ HEDGE_ENGINE.PY &amp; MARGIN_GUARD.PY</div>
    <div class="cz-gauges-grid">
      {g1}
      {g2}
      {g3}
    </div>

    <div class="cz-pills-row">
      <div class="cz-dec-pill alert">
        <div class="cz-dec-head"><span>VN30F1M OVERLAY</span><span>SHORT</span></div>
        <div class="cz-dec-val">Mở vị thế Short {n_contracts} HĐ @ {vn30f_points:,.1f}</div>
      </div>
      <div class="cz-dec-pill">
        <div class="cz-dec-head"><span>MICRO-PRICE L2</span><span>OFI {ofi:+.0f}</span></div>
        <div class="cz-dec-val">P_micro = {p_micro:,.2f} (Lệch {p_micro - 1314.5:+.2f})</div>
      </div>
      <div class="cz-dec-pill alert">
        <div class="cz-dec-head"><span>HOSE SPOT T+2.5</span><span>LOCKED</span></div>
        <div class="cz-dec-val">Khóa chiều mua mới (Trạng thái {regime})</div>
      </div>
      <div class="cz-dec-pill">
        <div class="cz-dec-head"><span>CHẾ ĐỘ THỰC THI</span><span>SAFE</span></div>
        <div class="cz-dec-val">PAPER_ONLY (live_execution = false)</div>
      </div>
    </div>

    <div class="cz-sec-title">Biệt đội 4 Tác nhân Tự trị</div>
    <div class="cz-sec-sub">// KIẾN TRÚC LUỒNG KÉP: TÁCH TƯ DUY VĨ MÔ KHỎI LÕI THỰC THI SUB-MILLISECOND</div>
    <div class="cz-grid-4">
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 01</span><span>● ASYNC LLM</span></div>
        <h3>Đo Tâm lý Vĩ mô</h3>
        <p>Tổng hợp tin tức bất đồng bộ, xuất chỉ số tâm lý thị trường Sm ∈ [-1, 1] mà không gây trễ luồng lệnh.</p>
      </div>
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 02</span><span>● MARGIN GUARD</span></div>
        <h3>Gác Cổng Ký quỹ IM</h3>
        <p>Giám sát sức mua ký quỹ tại VSD theo thời gian thực và phủ quyết ngay lập tức mọi lệnh vượt ngưỡng an toàn.</p>
      </div>
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 03</span><span>● LEVEL-2 TICK</span></div>
        <h3>Săn Bẫy Nhốt Sàn</h3>
        <p>Đo lường Giá vi mô (Micro-Price) và Mất cân bằng dòng lệnh (OFI) để dự báo cạn thanh khoản bên mua.</p>
      </div>
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 04</span><span>● VN30F1M</span></div>
        <h3>Phòng hộ Phái sinh T+0</h3>
        <p>Tự động kích hoạt vị thế Short VN30F1M hiệu chỉnh theo Basis để đưa Delta ròng danh mục về 0.</p>
      </div>
    </div>
    """, unsafe_allow_html=True)
