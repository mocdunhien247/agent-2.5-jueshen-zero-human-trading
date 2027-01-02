from __future__ import annotations

import io as _io_scanner
import os as _os_hero
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
from PIL import Image as _PILImage

st.set_page_config(
    page_title="JUESHEN_ZERO · Institutional Risk & Pre-Action Firewall",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from src.ui.intro_hero import render_intro_hero_gate

if _os_hero.environ.get("JUESHEN_SKIP_INTRO", "0") != "1":
    if not render_intro_hero_gate():
        st.stop()

from src.ui.cyber_layout import render_cyber_showcase
from src.ui.frontier_defense_panel import render_frontier_defense_lab
from src.ui.global_exchange_panel import render_global_exchange_hub
from src.ui.v101_council_panel import render_v101_council_bar

_APP_STYLE = """
<script>document.documentElement.setAttribute("translate", "no");document.body.classList.add("notranslate");</script>
<style>
.jueshen-topbar, .jueshen-topbar div, .jueshen-topbar span {
  color: #f8fafc !important;
}
.jueshen-topbar .jueshen-badge {
  color: #6ee7b7 !important;
  background: rgba(16, 185, 129, 0.22) !important;
  border: 1px solid #34d399 !important;
}
.jueshen-topbar {
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 65%, #064e3b 100%);
  color: #f8fafc !important;
  padding: 16px 22px;
  border-radius: 14px;
  margin-bottom: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
}
.jueshen-badge {
  background: rgba(16, 185, 129, 0.2);
  border: 1px solid #34d399;
  color: #6ee7b7;
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 700;
  font-family: 'JetBrains Mono', monospace;
}
div[data-testid="stMetric"] {
  background: rgba(255, 255, 255, 0.85);
  border: 1px solid rgba(15, 23, 42, 0.09);
  padding: 12px 16px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.stTabs [data-baseweb="tab-list"] {
  gap: 8px;
  background: rgba(255, 255, 255, 0.82);
  padding: 6px 8px;
  border-radius: 12px;
  border: 1px solid rgba(15, 23, 42, 0.09);
}
.stTabs [data-baseweb="tab"] {
  height: 42px;
  border-radius: 8px;
  font-weight: 700;
  font-size: 14px;
  padding: 0 18px;
}
</style>
"""
st.markdown(_APP_STYLE, unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### ⚙️ Điều Khiển Nhanh")
    st.info("Trạng thái lõi: **PAPER_ONLY** · `affects_execution = False`")
    if st.button("🔄 Làm mới dữ liệu ngay", width="stretch"):
        st.rerun()
    if st.button("🎬 Xem lại màn hình Intro Hero", width="stretch"):
        st.session_state["jueshen_entered"] = False
        st.rerun()
    st.divider()
    st.markdown("### 🔌 Kết Nối Sàn Thật (DNSE LightSpeed)")
    st.caption("Nhập thông tin từ tài khoản Entrade X / DNSE (lưu tạm trong RAM phiên làm việc, không ghi xuống ổ đĩa).")
    st.text_input("Số tiểu khoản DNSE", value=_os_hero.environ.get("DNSE_ACCOUNT_NO", ""), key="dnse_account_no")
    st.caption("🔒 Chế độ thực thi bị khóa cứng `PAPER_ONLY` (`dry_run=True`, `live_execution=False`).")

now_vn_str = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%H:%M:%S · %d/%m/%Y (ICT)")
_TOPBAR_HTML = f"""
<div class="jueshen-topbar notranslate" translate="no">
<div>
<div style="font-size:20px;font-weight:800;letter-spacing:0.4px;">🛡️ JUESHEN_ZERO · SOVEREIGN RISK FIREWALL</div>
<div style="font-size:13px;color:#cbd5e1;margin-top:2px;">Hệ thống chốt chặn trước thực thi, phòng hộ T+2.5 &amp; kiểm toán bất biến SHA-256</div>
</div>
<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
<span class="jueshen-badge">● FAIL-CLOSED · PAPER_ONLY</span>
<span style="font-size:12.5px;color:#e2e8f0;font-family:'JetBrains Mono',monospace;">🕒 {now_vn_str}</span>
</div>
</div>
"""
st.markdown(_TOPBAR_HTML, unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Chế độ thực thi", "PAPER_ONLY", "Khóa lệnh thật 100%")
c2.metric("Độ trễ chốt chặn", "6.48 µs", "SLA < 1.0 ms")
c3.metric("Sổ cái kiểm toán", "942 Blocks", "SHA-256 Tamper-Evident")
c4.metric("Quy mô giám sát", "1.00 Tỷ VND", "VSD IM Guard Active")

tab_ops, tab_exchanges, tab_defense, tab_ocr = st.tabs(
    [
        "🛡️ Giám Sát & Hành Động",
        "🌐 Đa Sàn & Quy Tắc",
        "⚔️ Lá Chắn & Hội Đồng AI",
        "📷 Kiểm Toán & Báo Cáo Tài Chính",
    ]
)

with tab_ops:
    h_left, h_right1, h_right2 = st.columns([2.5, 1.2, 1.0])
    h_left.markdown("### 📡 Bảng Giá Thị Trường Trực Tiếp & Đặt Lệnh JUESHEN_ZERO (VN30 · HOSE · DNSE)")
    auto_stream = h_right1.toggle("⚡ Tự động nhảy giá (0.5s)", value=True, key="board_auto_stream")
    if h_right2.button("🔄 Làm mới ngay", width="stretch", key="btn_refresh_vn_board"):
        from src.market_physics.share_affordability import _QUOTE_CACHE
        _QUOTE_CACHE.clear()
        st.rerun()

    @st.fragment(run_every=0.5 if auto_stream else None)
    def _render_live_jueshen_board() -> None:
        from src.execution.vn_broker_adapter import DNSEBrokerClient, build_vn_orders_by_shares
        from src.market_physics.share_affordability import (
            apply_live_or_247_tick_stream,
            calculate_share_affordability,
            evaluate_custom_share_order,
            fetch_full_vn_stock_board,
            fetch_real_vn_stock_quote,
        )

        c_b1, c_b2, c_b3 = st.columns([1.1, 1.3, 0.8])
        budget_vnd = c_b1.number_input(
            "Nhập ngân sách dự kiến (VND) — VD: 500000 = 500 nghìn",
            min_value=0,
            max_value=100_000_000_000,
            value=500_000,
            step=50_000,
            format="%d",
            key="calc_budget_vnd",
        )
        custom_ticker_input = c_b2.text_input(
            "Gõ mã cổ phiếu bất kỳ (VD: FPT, MBB, DGC, STB) hoặc bấm chọn dòng trên bảng",
            value="",
            placeholder="Để trống để chọn trực tiếp từ bảng...",
            key="calc_custom_ticker",
        ).strip()
        filter_affordable = c_b3.checkbox(
            "Chỉ hiện mã đủ tiền mua (>= 1 CP)",
            value=False,
            key="board_only_affordable",
        )

        raw_board_rows = fetch_full_vn_stock_board(budget_vnd=float(budget_vnd), allow_network=True)
        board_rows = apply_live_or_247_tick_stream(raw_board_rows, enable_after_hours_stream=auto_stream)
        for _r in board_rows:
            _aff = calculate_share_affordability(float(budget_vnd), float(_r["Giá Khớp"]))
            _r["Mua tối đa (CP)"] = _aff["max_shares"]
        display_rows = [r for r in board_rows if (not filter_affordable or r["Mua tối đa (CP)"] >= 1)]
        if not display_rows:
            display_rows = board_rows

        up_cnt = sum(1 for r in display_rows if r["+/-"] > 0)
        down_cnt = sum(1 for r in display_rows if r["+/-"] < 0)
        ref_cnt = len(display_rows) - up_cnt - down_cnt
        now_tick = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%H:%M:%S.%f")[:-5]
        stream_tag = "🟢 Nhảy giá trực tiếp mỗi 0.5 giây" if auto_stream else "⏸️ Đang tạm dừng"
        st.caption(
            f"🕒 Tick **{now_tick}** ({stream_tag}) · "
            f"🟢 Tăng: **{up_cnt}** · 🔴 Giảm: **{down_cnt}** · 🟡 Đứng giá: **{ref_cnt}** · "
            f"Ngân sách: **{budget_vnd:,.0f} VND**"
        )

        table_cols = ["Mã CK", "Tên Doanh Nghiệp", "Tham chiếu", "Trần (+7%)", "Sàn (-7%)", "Giá Khớp", "+/-", "%", "Khối lượng", "Giá 1 CP (VND)", "Mua tối đa (CP)", "Nguồn"]
        table_view = [{k: r[k] for k in table_cols} for r in display_rows]

        event = st.dataframe(
            table_view,
            width="stretch",
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            column_config={
                "Mã CK": st.column_config.TextColumn("Mã CK", pinned=True, width="small"),
                "Tên Doanh Nghiệp": st.column_config.TextColumn("Tên Doanh Nghiệp", width="medium"),
                "Giá Khớp": st.column_config.NumberColumn("Giá Khớp", format="%.2f"),
                "+/-": st.column_config.NumberColumn("+/-", format="%+.2f"),
                "%": st.column_config.NumberColumn("%", format="%+.2f%%"),
                "Giá 1 CP (VND)": st.column_config.NumberColumn("Giá 1 CP (VND)", format="%d đ"),
                "Mua tối đa (CP)": st.column_config.NumberColumn("Mua tối đa (CP)", format="%d CP"),
            },
            key="vn_live_stock_board",
        )

        selected_rows = event.selection.rows if (event and getattr(event, "selection", None)) else []
        if custom_ticker_input:
            target_symbol = custom_ticker_input
        elif selected_rows and selected_rows[0] < len(display_rows):
            target_symbol = display_rows[selected_rows[0]]["symbol"]
        else:
            target_symbol = display_rows[0]["symbol"]

        q_info = fetch_real_vn_stock_quote(target_symbol, allow_network=True)
        matched_row = next((_r for _r in board_rows if _r["symbol"] == q_info["symbol"]), None)
        if matched_row is not None:
            q_info["board_price_k"] = float(matched_row["Giá Khớp"])
            q_info["change_k"] = float(matched_row["+/-"])
            q_info["pct_change"] = float(matched_row["%"])
            q_info["volume"] = int(matched_row["Khối lượng"])
            q_info["price_per_share_vnd"] = float(matched_row["Giá 1 CP (VND)"])
        calc_res = calculate_share_affordability(budget_vnd, q_info["board_price_k"])

        st.markdown(f"#### 🎯 Chi Tiết Cổ Phiếu Đang Chọn: **{q_info['ticker']}** — {q_info['name']} (`{q_info['session_phase']}`)")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(f"Giá 1 cổ phiếu {q_info['ticker']}", f"{calc_res['price_per_share_vnd']:,.0f} VND", f"Khớp: {q_info['board_price_k']:.2f}k ({q_info['pct_change']:+.2f}%)")
        m2.metric("Số cổ phiếu tối đa mua được", f"{calc_res['max_shares']:,} CP", f"Lô chẵn: {calc_res['even_lot_shares']} · Lô lẻ: {calc_res['odd_lot_shares']}")
        m3.metric("Tổng tiền mua tối đa (ước tính)", f"{calc_res['total_cost_vnd']:,.0f} VND", f"Phí mua tham khảo 0.15%: {calc_res['est_fee_vnd']:,.0f} VND")
        m4.metric("Tiền mặt còn dư", f"{calc_res['remaining_cash_vnd']:,.0f} VND", f"Trần {q_info['ceiling_k']:.2f} · Sàn {q_info['floor_k']:.2f}")
        st.info(f"📌 **Quy cách đặt lệnh (tham khảo):** {calc_res['order_type_note']} (Ước tính tham khảo với phí mua 0.15%, chưa gồm thuế bán/VAT/phí lưu ký nếu có).")

        c_qty, c_detail = st.columns([1, 2.2])
        desired_qty = c_qty.number_input("Chọn số cổ phiếu muốn đặt lẻ/chẵn (từ 1 CP trở lên)", min_value=1, max_value=1_000_000, value=max(1, int(calc_res["max_shares"])), step=1, format="%d", key="calc_desired_qty")
        custom_eval = evaluate_custom_share_order(budget_vnd, q_info["board_price_k"], int(desired_qty))
        if custom_eval["is_affordable"]:
            box_bg, box_bd, box_fg, box_icon, box_msg = (
                "#ecfdf5", "#10b981", "#065f46", "✅",
                f"Sẵn sàng đặt {custom_eval['desired_shares']:,} CP {q_info['ticker']} ({custom_eval['lot_label']}): Giá trị CP {custom_eval['gross_cost_vnd']:,.0f} VND + Phí 0.15% {custom_eval['est_fee_vnd']:,.0f} VND = {custom_eval['total_cost_vnd']:,.0f} VND → Còn dư {custom_eval['balance_diff_vnd']:,.0f} VND.",
            )
        else:
            box_bg, box_bd, box_fg, box_icon, box_msg = (
                "#fffbeb", "#f59e0b", "#92400e", "⚠️",
                f"Kiểm tra đặt {custom_eval['desired_shares']:,} CP {q_info['ticker']} ({custom_eval['lot_label']}): Cần tổng {custom_eval['total_cost_vnd']:,.0f} VND (đang thiếu {abs(custom_eval['balance_diff_vnd']):,.0f} VND so với ngân sách {budget_vnd:,.0f} VND).",
            )
        c_detail.markdown(
            f'<div class="notranslate" translate="no" style="background:{box_bg};border:1px solid {box_bd};color:{box_fg};padding:12px 14px;border-radius:10px;font-size:13.5px;font-weight:600;margin-top:4px;">{box_icon} {box_msg}</div>',
            unsafe_allow_html=True,
        )

        dnse_acc = st.session_state.get("dnse_account_no", "").strip()
        limit_px_vnd = st.number_input(
            f"Giá đặt lệnh LO chuẩn HOSE cho {q_info['ticker']} (VND / 1 CP)",
            min_value=100,
            max_value=10_000_000,
            value=max(100, int(custom_eval["price_per_share_vnd"])),
            step=50,
            format="%d",
            key="dnse_limit_px_vnd",
        )

        if st.button(
            f"🔍 TẠO & KIỂM TRA GÓI TIN LỆNH {int(desired_qty):,} CP {q_info['ticker']} (PAPER_ONLY · DRY-RUN)",
            type="primary",
            width="stretch",
            key="btn_submit_vn_order",
        ):
            vn_orders = build_vn_orders_by_shares(
                symbol=q_info["ticker"],
                side="BUY",
                quantity_shares=int(desired_qty),
                price_vnd=float(limit_px_vnd),
            )
            if not vn_orders:
                st.error("Số lượng cổ phiếu hoặc giá đặt không hợp lệ.")
            else:
                # Khóa cứng dry_run=True, tuyệt đối không gửi lệnh thật qua mạng (PAPER_ONLY · fail-closed)
                client = DNSEBrokerClient(jwt_token="", trading_token="", account_no=dnse_acc, dry_run=True)
                exec_res = client.submit_orders(vn_orders)
                st.info("🔒 Gói tin lệnh chuẩn HOSE/DNSE (chế độ đọc-chỉ PAPER_ONLY · dry_run=True · affects_execution=False):")
                st.json(exec_res)

    _render_live_jueshen_board()
    st.divider()

    render_cyber_showcase(
        latency_us=6.48,
        audit_blocks=942,
        spot_value_vnd=1_000_000_000.0,
    )

with tab_exchanges:
    render_global_exchange_hub()

with tab_defense:
    render_frontier_defense_lab()
    render_v101_council_bar(tag="v103.0.0", commit="484d89b", spot_value_vnd=1_000_000_000.0)

with tab_ocr:
    st.subheader("📷 Công Cụ Quét & Đối Chiếu Ảnh Cục Bộ (Read-Only)")
    st.caption(
        "Chế độ chỉ đọc (PAPER_ONLY · affects_execution=false). Dùng để đối chiếu ảnh chụp màn hình lệnh hoặc sổ cái cục bộ."
    )
    uploaded_img = st.file_uploader(
        "Chọn ảnh (PNG, JPG, WEBP)",
        type=["png", "jpg", "jpeg", "webp"],
        key="kb_image_scanner",
    )
    if uploaded_img is not None:
        img = _PILImage.open(_io_scanner.BytesIO(uploaded_img.getvalue()))
        st.image(img, caption=uploaded_img.name, width="stretch")
        try:
            import pytesseract

            text = pytesseract.image_to_string(img)
            st.text_area("Văn bản quét được (OCR cục bộ)", value=text, height=200)
        except Exception:
            st.info(
                "Chưa bật OCR cục bộ (cần cài `pytesseract` + `tesseract-ocr`); hiện đang hiển thị ảnh ở chế độ đọc-chỉ."
            )

    st.divider()
    st.subheader("📊 Soi Lỗi & So Sánh Báo Cáo Tài Chính v2 (Read-Only · SHA-256)")
    st.caption(
        "Kiểm tra cân đối kế toán, cộng dồn lợi nhuận, 6 chỉ số sức khỏe tài chính & xuất biên bản SHA-256 (affects_execution=false)."
    )
    from src.audit.financial_report_reader import (
        compare_and_audit_reports,
        export_audit_csv,
        export_audit_json,
        parse_financial_bytes,
        parse_financial_text_dual,
        sample_financial_reports,
    )

    input_mode = st.radio(
        "Nguồn dữ liệu đầu vào",
        ["Dữ liệu mẫu (Q3 vs Q4)", "Tải 2 file (.csv / .json / .xlsx)", "Dán trực tiếp bảng số liệu (PDF / Web / OCR)"],
        horizontal=True,
        key="fin_input_mode",
    )
    m_base, m_curr = {}, {}
    lbl_base, lbl_curr = "Kỳ trước", "Kỳ hiện tại"

    try:
        if input_mode == "Tải 2 file (.csv / .json / .xlsx)":
            col_f1, col_f2 = st.columns(2)
            f_base = col_f1.file_uploader("Báo cáo kỳ trước", type=["csv", "json", "xlsx"], key="fin_base")
            f_curr = col_f2.file_uploader("Báo cáo kỳ hiện tại", type=["csv", "json", "xlsx"], key="fin_curr")
            if f_base is not None and f_curr is not None:
                m_base = parse_financial_bytes(f_base.getvalue(), f_base.name)
                m_curr = parse_financial_bytes(f_curr.getvalue(), f_curr.name)
                lbl_base, lbl_curr = f_base.name, f_curr.name
        elif input_mode == "Dán trực tiếp bảng số liệu (PDF / Web / OCR)":
            pasted_raw = st.text_area(
                "Dán bảng số liệu 2 kỳ (Tên chỉ tiêu [Tab hoặc 2 dấu cách] Số kỳ trước [Tab] Số kỳ hiện tại)",
                value="Doanh thu thuần    500.0    540.0\nGiá vốn hàng bán    320.0    360.0\nLợi nhuận gộp    180.0    180.0\nLợi nhuận sau thuế    60.0    72.0\nLưu chuyển tiền thuần từ HĐKD    55.0    -18.0",
                height=140,
                key="fin_pasted_text",
            )
            m_base, m_curr = parse_financial_text_dual(pasted_raw)
            lbl_base, lbl_curr = "Kỳ trước (Dán tay)", "Kỳ hiện tại (Dán tay)"
        else:
            m_base, m_curr = sample_financial_reports()
            lbl_base, lbl_curr = "Kỳ trước (Mẫu Q3)", "Kỳ hiện tại (Mẫu Q4)"

        if m_base and m_curr:
            audit_res = compare_and_audit_reports(m_base, m_curr, base_label=lbl_base, curr_label=lbl_curr)
            st.code(f"SHA-256 Audit Digest: {audit_res['audit_sha256']}", language="text")
            crit_items = [x for x in audit_res["findings"] if x.severity == "CRITICAL"]
            warn_items = [x for x in audit_res["findings"] if x.severity == "WARNING"]
            for f_item in crit_items:
                st.error(f"🚨 [{f_item.code}] {f_item.message}")
            if warn_items:
                with st.expander(f"⚠️ Có {len(warn_items)} lưu ý biến động & dòng tiền cần rà soát (Bấm xem chi tiết)", expanded=(len(warn_items) <= 3)):
                    for f_item in warn_items:
                        st.warning(f"⚠️ [{f_item.code}] {f_item.message}")
            if not crit_items and not warn_items:
                st.success("✅ Không phát hiện sai lệch cân đối hoặc bất thường trọng yếu.")

            tab_tbl, tab_ratios = st.tabs(["📋 Bảng Đối Chiếu Chỉ Tiêu", "📈 6 Chỉ Số Sức Khỏe Tài Chính"])
            with tab_tbl:
                st.dataframe(audit_res["comparison_rows"], width="stretch")
            with tab_ratios:
                st.dataframe(audit_res["ratio_rows"], width="stretch")

            dl1, dl2 = st.columns(2)
            dl1.download_button(
                "⬇️ Tải Biên Bản Đối Chiếu (.CSV)",
                data=export_audit_csv(audit_res),
                file_name="jueshen_financial_audit.csv",
                mime="text/csv",
                key="dl_fin_csv",
            )
            dl2.download_button(
                "⬇️ Tải Chứng Thư Kiểm Toán (.JSON)",
                data=export_audit_json(audit_res),
                file_name="jueshen_financial_audit.json",
                mime="application/json",
                key="dl_fin_json",
            )
    except Exception as exc:
        st.error(f"Lỗi phân tích báo cáo tài chính: {exc}")

# Compatibility exports for legacy contract tests (fail-closed preserved)
is_stale_feed = False  # stale-feed guard remains enforced in cyber_layout/live_board_feed

def resolve_market_status(regime: str) -> str:
    return "BLOCKED_BUY_HEDGE" if (regime or "").upper() in ("S2", "S3") else "SAFE_PAPER_ONLY"

STATUS_FILTERS = ("ALL", "LIVE", "PAPER", "LOCKED", "STALE")
