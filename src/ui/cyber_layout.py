import streamlit as st

def render_cyber_showcase(latency_us: float = 6.48, audit_blocks: int = 942):
    st.markdown(f"""
    <style>
      @import url('https://googleapis.com');
      
      /* Ẩn header/padding thừa của Streamlit để full-bleed giống web app độc lập */
      header[data-testid="stHeader"] {{ background: transparent !important; }}
      .block-container {{ padding-top: 1.5rem !important; max-width: 1380px !important; }}
      
      .cz-nav {{
        display: flex; justify-content: space-between; align-items: center;
        padding: 14px 24px; border-bottom: 1px solid rgba(16, 185, 129, 0.2);
        background: rgba(4, 7, 6, 0.85); backdrop-filter: blur(12px);
        font-family: 'JetBrains Mono', monospace; font-size: 13px; margin-bottom: 48px;
      }}
      .cz-logo {{ font-weight: 700; color: #fff; letter-spacing: 1px; font-size: 15px; }}
      .cz-logo span {{ background: #10b981; color: #040706; padding: 2px 6px; border-radius: 3px; margin-right: 8px; }}
      .cz-links {{ display: flex; gap: 28px; color: #94a3b8; }}
      .cz-pill {{ color: #10b981; border: 1px solid rgba(16,185,129,0.4); padding: 6px 14px; border-radius: 4px; background: rgba(16,185,129,0.08); }}
      
      .cz-hero {{ padding: 20px 10px 50px 10px; font-family: 'Inter', sans-serif; }}
      .cz-hero h1 {{ font-size: 54px; font-weight: 800; line-height: 1.12; color: #f8fafc; margin-bottom: 20px; letter-spacing: -1.5px; }}
      .cz-hero h1 em {{ font-style: normal; color: #10b981; text-shadow: 0 0 28px rgba(16,185,129,0.45); }}
      .cz-hero p {{ font-size: 18px; color: #94a3b8; max-width: 760px; line-height: 1.6; }}
      
      .cz-stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; margin: 40px 0 60px 0; border-top: 1px solid rgba(255,255,255,0.08); padding-top: 28px; }}
      .cz-stat-num {{ font-family: 'JetBrains Mono', monospace; font-size: 46px; font-weight: 700; color: #fff; }}
      .cz-stat-lbl {{ font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #10b981; text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }}
      
      .cz-sec-title {{ font-family: 'Inter', sans-serif; font-size: 36px; font-weight: 800; color: #fff; margin: 48px 0 8px 0; }}
      .cz-sec-sub {{ font-family: 'JetBrains Mono', monospace; font-size: 13px; color: #64748b; margin-bottom: 28px; }}
      
      .cz-grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; margin-bottom: 56px; }}
      .cz-card {{
        background: rgba(10, 16, 14, 0.78); border: 1px solid rgba(16, 185, 129, 0.22);
        border-radius: 6px; padding: 22px; position: relative; transition: all 0.2s ease;
      }}
      .cz-card:hover {{ border-color: #10b981; transform: translateY(-3px); box-shadow: 0 10px 30px rgba(16,185,129,0.12); }}
      .cz-card-badge {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #10b981; display: flex; justify-content: space-between; margin-bottom: 12px; }}
      .cz-card h3 {{ font-family: 'Inter', sans-serif; font-size: 18px; font-weight: 700; color: #f1f5f9; margin: 0 0 10px 0; }}
      .cz-card p {{ font-family: 'Inter', sans-serif; font-size: 13.5px; color: #94a3b8; line-height: 1.55; margin: 0; }}
      
      .cz-step-num {{ font-family: 'JetBrains Mono', monospace; font-size: 56px; font-weight: 800; color: rgba(16, 185, 129, 0.14); line-height: 1; margin-bottom: 12px; }}
      
      .cz-term {{
        background: #030504; border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 8px;
        font-family: 'JetBrains Mono', monospace; overflow: hidden; margin-bottom: 40px;
      }}
      .cz-term-bar {{ background: rgba(16,185,129,0.08); padding: 10px 16px; display: flex; gap: 8px; align-items: center; border-bottom: 1px solid rgba(16,185,129,0.2); }}
      .cz-dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
      .cz-term-body {{ padding: 20px; font-size: 13px; line-height: 1.75; color: #cbd5e1; }}
      .cz-ok {{ color: #10b981; }}
      .cz-warn {{ color: #fbbf24; }}
      .cz-crit {{ color: #f43f5e; }}
    </style>

    <div class="cz-nav">
      <div class="cz-logo"><span>JUESHEN</span>AGENT-2.5 // ZERO-HUMAN RGOS</div>
      <div class="cz-links">
        <span>TRỰC TIẾP</span>
        <span>BIỆT ĐỘI AGENT</span>
        <span>QUY TRÌNH T+2.5</span>
        <span>SỔ CÁI SHA-256</span>
      </div>
      <div class="cz-pill">● LIVE CORE · {latency_us:.2f} µs</div>
    </div>

    <div class="cz-hero">
      <h1>Một hệ thống quản trị rủi ro vận hành hoàn toàn bởi <em>các tác nhân trí tuệ nhân tạo.</em></h1>
      <p>Giải quyết triệt để vòng lặp thanh toán T+2.5 và bẫy nhốt sàn HOSE/HNX bằng phân tích vi cấu trúc sổ lệnh Level-2 kết hợp phòng hộ phái sinh VN30F1M tự động.</p>
      
      <div class="cz-stats">
        <div>
          <div class="cz-stat-num">04</div>
          <div class="cz-stat-lbl">Tác nhân tự trị (Autonomous Agents)</div>
        </div>
        <div>
          <div class="cz-stat-num">{latency_us:.2f} µs</div>
          <div class="cz-stat-lbl">Độ trễ lõi ra quyết định (Core p50)</div>
        </div>
        <div>
          <div class="cz-stat-num">{audit_blocks}</div>
          <div class="cz-stat-lbl">Khối sổ cái kiểm toán SHA-256</div>
        </div>
      </div>
    </div>

    <div class="cz-sec-title">Biệt đội tác nhân phân nhiệm</div>
    <div class="cz-sec-sub">// KIẾN TRÚC LUỒNG KÉP: TÁCH TƯ DUY VĨ MÔ KHỎI LÕI THỰC THI SUB-MILLISECOND</div>
    <div class="cz-grid-4">
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 01</span><span>● ĐANG CHẠY</span></div>
        <h3>Đo Tâm lý Vĩ mô (LLM)</h3>
        <p>Tổng hợp tin tức và báo cáo bất đồng bộ, xuất chỉ số tâm lý thị trường Sm ∈ [-1, 1] mà không làm trễ luồng khớp lệnh.</p>
      </div>
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 02</span><span>● FAIL-CLOSED</span></div>
        <h3>Gác Cổng Ký quỹ (Margin)</h3>
        <p>Giám sát tỷ lệ ký quỹ ban đầu (IM) tại VSD theo thời gian thực và phủ quyết ngay lập tức mọi lệnh vượt ngưỡng an toàn.</p>
      </div>
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 03</span><span>● LEVEL-2 TICK</span></div>
        <h3>Săn Bẫy Nhốt Sàn (OFI)</h3>
        <p>Đo lường Giá vi mô (Micro-Price) và Mất cân bằng dòng lệnh (OFI) để dự báo xác suất cạn thanh khoản bên mua trước 15 phút.</p>
      </div>
      <div class="cz-card">
        <div class="cz-card-badge"><span>AGENT 04</span><span>● VN30F1M</span></div>
        <h3>Phòng hộ Phái sinh T+0</h3>
        <p>Tự động kích hoạt vị thế Short VN30F1M tối ưu phương sai hiệu chỉnh theo Basis để đưa Delta ròng danh mục về 0.</p>
      </div>
    </div>

    <div class="cz-sec-title">Từ tín hiệu vi mô đến bảo toàn NAV</div>
    <div class="cz-sec-sub">// CHU TRÌNH XỬ LÝ TỰ ĐỘNG 4 BƯỚC KHI THỊ TRƯỜNG BIẾN ĐỘNG CỰC ĐOAN</div>
    <div class="cz-grid-4">
      <div class="cz-card">
        <div class="cz-step-num">01</div>
        <h3>Đọc Sổ lệnh L2</h3>
        <p>Thu thập nhịp đập giá và khối lượng 3 bước giá tốt nhất, loại bỏ nhiễu đặt/hủy lệnh ảo (Spoofing).</p>
      </div>
      <div class="cz-card">
        <div class="cz-step-num">02</div>
        <h3>Chẩn đoán Vùng S1–S2</h3>
        <p>Phát hiện dòng tiền rút khỏi bên mua (OFI &lt; -200), lập tức khóa chiều mua mới để ngăn kẹt vốn T+2.5.</p>
      </div>
      <div class="cz-card">
        <div class="cz-step-num">03</div>
        <h3>Kéo lưới Phái sinh</h3>
        <p>Tính toán tỷ lệ phòng hộ h*_t và bắn lệnh Short nguyên lô VN30F1M bù đắp thiệt hại cho danh mục cơ sở.</p>
      </div>
      <div class="cz-card">
        <div class="cz-step-num">04</div>
        <h3>Khóa Sổ cái SHA-256</h3>
        <p>Niêm phong toàn bộ chuỗi quyết định và tham số vào cơ sở dữ liệu bất biến phục vụ kiểm toán tổ chức.</p>
      </div>
    </div>

    <div class="cz-term">
      <div class="cz-term-bar">
        <span class="cz-dot" style="background:#ef4444;"></span>
        <span class="cz-dot" style="background:#f59e0b;"></span>
        <span class="cz-dot" style="background:#10b981;"></span>
        <span style="color:#64748b; font-size:12px; margin-left:8px;">jueshen-core-engine — zsh — 6.48µs</span>
      </div>
      <div class="cz-term-body">
        <div><span class="cz-ok">✓ [INIT]</span> JUESHEN_ZERO v5.2.0 Core Engine online. Mode: <b>PAPER_SAFE_LOCK (live_execution=false)</b></div>
        <div><span class="cz-warn">▲ [S1_ALERT]</span> HOSE_VN30 Micro-Price divergence detected | OFI = -245.0 | Basis = -14.5 pts</div>
        <div><span class="cz-crit">■ [S2_HEDGE]</span> Floor-lock probability P(Lock) = 84.2% &rarr; Triggering VN30F1M Dynamic Hedge (h*_t = 0.85)</div>
        <div><span class="cz-ok">✓ [MARGIN_GUARD]</span> Verified VSD Initial Margin (IM = 17.5%) &rarr; Approved <b>SHORT 7x VN30F1M</b> @ 1,300.0</div>
        <div><span class="cz-ok">✓ [FORENSIC_SHA]</span> Committed Block #{audit_blocks} | Latency: {latency_us:.2f} µs | Hash: 9f84c2e1...7b30a4</div>
      </div>
    </div>
    """, unsafe_allow_html=True)
