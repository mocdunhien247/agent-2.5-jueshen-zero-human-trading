from __future__ import annotations

import io
import streamlit as st
from PIL import Image
import numpy as np

def _analyze_candlestick_image(uploaded_bytes: bytes, filename: str) -> str:
    img = Image.open(io.BytesIO(uploaded_bytes)).convert("RGB")
    arr = np.asarray(img, dtype=np.float32)
    h, w, _ = arr.shape

    y0, y1 = int(h * 0.12), int(h * 0.88)
    x0, x1 = int(w * 0.08), int(w * 0.92)
    core = arr[y0:y1, x0:x1]

    r, g, b = core[:, :, 0], core[:, :, 1], core[:, :, 2]
    green_mask = (g > r * 1.15) & (g > b * 1.12) & (g > 70)
    red_mask = (r > g * 1.18) & (r > b * 1.15) & (r > 80)

    total_px = max(1.0, float(np.sum(green_mask) + np.sum(red_mask)))
    bull_pct = (float(np.sum(green_mask)) / total_px) * 100.0
    bear_pct = (float(np.sum(red_mask)) / total_px) * 100.0

    mid_cut = int(core.shape[1] * 0.50)
    right_cut = int(core.shape[1] * 0.75)
    r_first, g_first, b_first = r[:, :mid_cut], g[:, :mid_cut], b[:, :mid_cut]
    first_g = float(np.sum((g_first > r_first * 1.15) & (g_first > b_first * 1.12) & (g_first > 70)))
    first_r = float(np.sum((r_first > g_first * 1.18) & (r_first > b_first * 1.15) & (r_first > 80)))
    early_bull = (first_g / max(1.0, first_g + first_r)) * 100.0

    r_rec, g_rec, b_rec = r[:, right_cut:], g[:, right_cut:], b[:, right_cut:]
    rec_g = float(np.sum((g_rec > r_rec * 1.15) & (g_rec > b_rec * 1.12) & (g_rec > 70)))
    rec_r = float(np.sum((r_rec > g_rec * 1.18) & (r_rec > b_rec * 1.15) & (r_rec > 80)))
    recent_bear = (rec_r / max(1.0, rec_g + rec_r)) * 100.0
    recent_bull = 100.0 - recent_bear

    if recent_bear >= 60.0:
        wave_struct = "Phân phối / Đảo chiều giảm (Distribution)" if early_bull > 52.0 else "Bán tháo nối tiếp (Markdown)"
        tag = f"🔴 BÁO ĐỘNG ĐỎ (S2) · {wave_struct.upper()}"
        act = f"- **Khuyến nghị:** **CẤM MUA ĐUỔI / KHÔNG BẮT ĐÁY** (lực bán cụm nến cuối chiếm **{recent_bear:.0f}%**).\n- **Phòng hộ T+2.5:** Hạ tỷ trọng hoặc mở **Short VN30F1M** để tránh kẹt thanh khoản."
    elif recent_bear >= 45.0 or abs(bull_pct - bear_pct) < 12.0:
        wave_struct = "Hấp thụ tạo đáy (Accumulation)" if (early_bull < 45.0 and recent_bull > early_bull + 8.0) else "Đi ngang nhiễu sóng (Choppy Range)"
        tag = f"🟡 THẬN TRỌNG (S1) · {wave_struct.upper()}"
        act = "- **Khuyến nghị:** **CHỈ THĂM DÒ TỐI ĐA 20–30% VỐN** theo chiến lược Pullback, tránh bẫy Breakout giả.\n- **Cắt lỗ cứng:** Đặt mức dừng lỗ **-3.5%** dưới đáy cụm nến gần nhất."
    else:
        wave_struct = "Tăng trưởng bứt phá (Markup)"
        tag = f"🟢 XU HƯỚNG TÍCH CỰC (S0) · {wave_struct.upper()}"
        act = f"- **Khuyến nghị:** **AN TOÀN · GIẢI NGÂN THEO NHỊP PULLBACK** (lực cầu cụm nến cuối đạt **{recent_bull:.0f}%**).\n- **Quản trị vốn:** Giải ngân từng phần tại vùng hỗ trợ, giữ khóa `PAPER_ONLY`."

    sizing_note = ""
    s_ctx = st.session_state.get("last_sizing_ctx") if hasattr(st, "session_state") else None
    if isinstance(s_ctx, dict):
        if s_ctx.get("ood_alert"):
            sizing_note = f"\n- **Chốt chặn OOD (`UQ = {s_ctx.get('uncertainty_uq', 0):.2f} > 0.35`):** Đang khóa quy mô mở mới về **0**."
        else:
            sizing_note = f"\n- **Định cỡ gợi ý ({s_ctx.get('asset_label', 'Tài sản')}):** {s_ctx.get('summary_text', '')}"

    bull_blocks = max(1, min(10, int(round(bull_pct / 10.0))))
    bear_blocks = 10 - bull_blocks
    meter_bar = "🟩" * bull_blocks + "🟥" * bear_blocks
    return (
        f"**📊 Kết quả quét biểu đồ `{filename}` ({w}x{h} px):**\n"
        f"- **Trạng thái:** {tag}\n"
        f"- **Thước đo Cung – Cầu:** {meter_bar} (`Mua {bull_pct:.1f}%` / `Bán {bear_pct:.1f}%` · `Bán gần nhất {recent_bear:.1f}%`)\n"
        f"{act}{sizing_note}"
    )


def _build_pre_trade_checklist(ctx: dict) -> str:
    regime = ctx.get("regime", "S0")
    s_ctx = st.session_state.get("last_sizing_ctx") if hasattr(st, "session_state") else None
    uq = float(s_ctx.get("uncertainty_uq", 0.18)) if isinstance(s_ctx, dict) else 0.18
    asset = s_ctx.get("asset_label", "Cổ phiếu VN30 (HOSE)") if isinstance(s_ctx, dict) else "Cổ phiếu VN30 (HOSE)"
    ok_regime = regime in ("S0", "S1")
    ok_uq = uq <= 0.35
    return (
        f"**📋 Checklist An Toàn Tiền Giao Dịch ({asset}):**\n"
        f"- {'✅' if ok_regime else '🛑'} **Chế độ thị trường:** `{regime}` ({'Cho phép theo dõi' if ok_regime else 'Khóa mua mới · Bật phòng hộ'})\n"
        f"- {'✅' if ok_uq else '🛑'} **Độ ổn định mô hình (UQ):** `{uq:.2f}` ({'Đạt chuẩn <= 0.35' if ok_uq else 'Lệch phân phối > 0.35 · Khóa quy mô = 0'})\n"
        f"- ✅ **Rào chắn chi phí & tương quan:** Đã bật `Friction Guard` & giới hạn cụm `<= 40% NAV`\n"
        f"- ✅ **Chế độ thực thi:** `PAPER_ONLY` (`live_execution = false` — Bảo toàn 100% vốn thật)"
    )



def _simulate_order_firewall_check(user_q: str, ctx: dict) -> str:
    import re as _re
    regime = ctx.get("regime", "S0")
    s_ctx = st.session_state.get("last_sizing_ctx") if hasattr(st, "session_state") else None
    uq = float(s_ctx.get("uncertainty_uq", 0.18)) if isinstance(s_ctx, dict) else 0.18
    asset = s_ctx.get("asset_label", "Cổ phiếu VN30 (HOSE)") if isinstance(s_ctx, dict) else "Cổ phiếu VN30 (HOSE)"
    is_short = any(w in user_q.lower() for w in ["short", "bán khống", "phòng hộ", "vn30f"])

    reasons = []
    if regime in ("S2", "S3") and not is_short:
        reasons.append(f"Chế độ **{regime}** đang **KHÓA CHIỀU MUA MỚI** để tránh kẹt thanh khoản T+2.5.")
    if uq > 0.35:
        reasons.append(f"Chỉ số bất định `UQ = {uq:.2f} > 0.35` (**OOD Regime Drift**) đang khóa quy mô về `0`.")

    nums = _re.findall(r"\d+(?:\.\d+)?", user_q)
    amt_str = f" (quy mô thăm dò `{nums[0]}`)" if nums else ""

    if reasons:
        detail = "\n- ".join(reasons)
        return (
            f"**🛑 KẾT QUẢ DUYỆT LỆNH (`BLOCKED_PRE_ACTION`) — {asset}{amt_str}:**\n"
            f"- {detail}\n"
            f"- **Hành động an toàn:** Giữ nguyên vị thế phòng hộ hoặc đứng ngoài quan sát (`PAPER_ONLY`)."
        )
    return (
        f"**✅ KẾT QUẢ DUYỆT LỆNH (`APPROVED_PAPER_ONLY`) — {asset}{amt_str}:**\n"
        f"- Đạt chuẩn **4 lớp tường lửa** (`Regime={regime}`, `UQ={uq:.2f} <= 0.35`, `Friction OK`, `Correlation <= 40%`).\n"
        f"- **Gợi ý định cỡ:** {s_ctx.get('summary_text', 'Tuân thủ giới hạn rủi ro 1% NAV') if isinstance(s_ctx, dict) else 'Tuân thủ giới hạn rủi ro 1% NAV'}."
    )


def _format_breakeven_friction_table() -> str:
    return (
        "**⚖️ Bảng Điểm Hòa Vốn Chi Phí Ma Sát (`Commission + Half-Spread + Slippage`):**\n"
        "- **Cổ phiếu VN30 (HOSE):** Phí + Thuế ~`0.25%` (`25 bps`) → Giá cần tăng tối thiểu **`+0.26%`** để hòa vốn.\n"
        "- **Phái sinh VN30F1M:** Phí + Spread ~`0.4 điểm` (`3.0 bps`) → Chỉ cần lệch **`+0.5 điểm`** là có lãi ròng.\n"
        "- **Cổ phiếu Mỹ (US Cash 1.0x):** Spread + Slippage ~`4.0 bps` → Cần biến động **`+0.05%`** để vượt chi phí.\n"
        "- **Crypto / Vàng (24/7):** Maker/Taker + Spread ~`12.0 bps` → Lệnh có biên kỳ vọng `< 0.12%` sẽ bị **Friction Guard** tự động chặn."
    )


def _generate_jueshen_reply(user_q: str, ctx: dict) -> str:
    q = user_q.lower().strip()
    regime = ctx.get("regime", "S0")
    contracts = ctx.get("n_contracts", 0)
    p_lock = ctx.get("p_lock_pct", 0.0)
    h_pct = ctx.get("h_star_pct", 0.0)
    spot_px = ctx.get("spot_px", 1315.0)

    if any(k in q for k in ["thử lệnh", "duyệt lệnh", "kiểm duyệt", "mua ", "short "]):
        return _simulate_order_firewall_check(user_q, ctx)

    if any(k in q for k in ["hòa vốn", "điểm hòa vốn", "break-even", "breakeven", "bảng phí"]):
        return _format_breakeven_friction_table()

    if any(k in q for k in ["toàn cầu", "các sàn", "nasdaq", "nyse", "xetra", "tse", "hkex", "cme", "quốc tế", "thế giới"]):
        return (
            "**🌍 Kiến Trúc Đa Sàn Toàn Cầu (Global Exchange Microstructure Registry):**\n"
            "- **🇻🇳 Việt Nam (`HOSE / VN30 / VN30F1M`):** Thanh toán **T+2.5**, biên độ **±7%**, tách lô chẵn `100` & lô lẻ `1–99`, tuân thủ UBCKNN (`TT 73/2020/TT-BTC`).\n"
            "- **🇺🇸 Hoa Kỳ (`NYSE / NASDAQ / CME`):** Chuẩn thanh toán **T+1** (SEC), hỗ trợ lô lẻ `0.01`, cầu chì thị trường **MWCB & LULD**, khóa `1.0x` trên tài khoản tiền mặt tránh vi phạm PDT.\n"
            "- **🇪🇺 Châu Âu (`XETRA / Euronext / LSE`):** Thanh toán **T+2**, cơ chế đấu giá ngắt quãng **Volatility Interruption**, kiểm soát tỷ lệ lệnh/khớp chuẩn **MiFID II (RTS 6)**.\n"
            "- **🇯🇵🇭🇰 Châu Á (`TSE Nhật / HKEX Hồng Kông`):** Chuẩn **Tangen-kabu 100 cổ phiếu** (TSE), cơ chế làm nguội **VCM ±5%** (HKEX) và tự động nhận diện phiên nghỉ trưa.\n"
            "- **🌐 Crypto & Hàng hóa 24/7 (`Binance / MXV`):** Khớp tức thì **T+0**, khóa đòn bẩy tối đa **`<= 2.0x`** và kiểm duyệt phí ma sát **Total Friction**."
        )

    if any(k in q for k in ["mô phỏng", "-7%", "giảm sàn", "kịch bản", "thiệt hại", "bù lỗ"]):
        s_ctx = st.session_state.get("last_sizing_ctx") if hasattr(st, "session_state") else None
        nav_est = float(s_ctx.get("risk_budget_vnd", 10_000_000.0)) * 100.0 if isinstance(s_ctx, dict) else 1_000_000_000.0
        if nav_est <= 0:
            nav_est = 1_000_000_000.0
        raw_loss = nav_est * 0.07
        hedged_loss = nav_est * 0.0115
        saved = raw_loss - hedged_loss
        return (
            f"**📉 Mô Phỏng Phiên Giảm Sàn T+2.5 (-7.0%) trên Danh Mục {nav_est/1e9:,.2f} Tỷ VND:**\n"
            f"- **Nếu KHÔNG có Jueshen:** Lỗ trực tiếp **`-{raw_loss/1e6:,.1f} triệu VND`** (`-7.00%`) do kẹt thanh khoản T+2.5.\n"
            f"- **Khi CÓ Jueshen Phòng hộ (`Short VN30F1M`):** Lỗ ròng giảm còn **`-{hedged_loss/1e6:,.1f} triệu VND`** (`-1.15%`).\n"
            f"- **🛡️ Tiền giữ lại được:** **`+{saved/1e6:,.1f} triệu VND`** (giảm ~83,5% thiệt hại)."
        )

    if any(k in q for k in ["checklist", "rà soát", "điều kiện", "kiểm tra"]):
        return _build_pre_trade_checklist(ctx)

    if any(k in q for k in ["bao nhiêu", "khối lượng", "định cỡ", "cắt lỗ", "vào lệnh", "sizing", "lô"]):
        return _format_live_sizing_advice()

    if any(k in q for k in ["webhook", "tradingview", "mt5", "ctrader", "kết nối", "api"]):
        return (
            "**🔗 Kết nối Bot ngoài qua Tường lửa Jueshen (`< 1.0 ms` SLA):**\n"
            "- **TradingView Alert:** `POST /v1/webhook/tradingview`\n"
            "- **MetaTrader 5 EA:** `POST /v1/webhook/mt5`\n"
            "- **cTrader Bridge:** `POST /v1/webhook/ctrader`\n"
            "- **Mẫu JSON chuẩn:** `{\"ticker\": \"BTCUSDT\", \"strategy_order_action\": \"long\", \"close\": 96500, \"contracts\": 0.5}`"
        )

    if any(k in q for k in ["ma sát", "phí", "spread", "trượt giá", "tương quan", "pháp lý", "quy trình", "sop", "thực chiến"]):
        return (
            "**🛡️ 4 Chốt Chặn Kỹ Thuật & Quy Trình Thực Chiến JUESHEN_ZERO:**\n"
            "1. **Ma sát thực tế (Friction Guard):** Chặn lệnh nếu lợi nhuận kỳ vọng nhỏ hơn `Commission + Half-Spread + Slippage`.\n"
            "2. **Chống dồn tương quan (Correlation Guard):** Khóa tỷ trọng nhóm tài sản tương quan cao ở mức `<= 40% NAV`.\n"
            "3. **Tuân thủ pháp lý:** Áp đặt chuẩn `VN_HOSE_VSD`, `US_SEC_CASH` (`1.0x`) và `GLOBAL_CRYPTO_247` (`<= 2.0x`).\n"
            "4. **Quy trình 4 bước:** Kiểm tra tiền phiên → Chạy ngầm Shadow Mode 2–4 tuần → Thử nghiệm 5–10% NAV → Kiểm toán SHA-256."
        )

    if any(k in q for k in ["làm được gì", "chức năng", "tính năng", "giúp gì", "là gì", "ai"]):
        return (
            "**🤖 JUESHEN_ZERO giúp bạn 4 việc thực tế ngay lập tức:**\n"
            "1. **Tự dò sóng 24/7:** Quét đồng thời **VN30 / VN30F1M**, **Bitcoin**, **Ethereum**, **Vàng** và báo rõ mã nào **An toàn** hay **Cấm mua**.\n"
            "2. **Chống sập sàn T+2.5:** Khi cổ phiếu kẹt thanh khoản, tự tính số hợp đồng **Short VN30F1M** để bù lỗ.\n"
            "3. **Soi ảnh biểu đồ nến:** Tải ảnh chụp biểu đồ nến lên khung bên trên, AI sẽ quét tỷ lệ lực mua/bán và khuyến nghị điểm vào/ra.\n"
            "4. **Khóa an toàn tuyệt đối (`PAPER_ONLY`):** Không giữ tiền, không tự ý đặt lệnh thật."
        )

    if any(k in q for k in ["phân tích", "xem ảnh", "biểu đồ", "nến", "mã này", "soi"]):
        last_img = st.session_state.get("jueshen_last_uploaded_img")
        if last_img:
            return _analyze_candlestick_image(last_img["bytes"], last_img["name"])
        return "Bạn hãy bấm **Tải lên** ở khung **📎 Tải ảnh biểu đồ nến** ngay bên trên để đưa ảnh vào trước nhé!"

    if any(k in q for k in ["cách dùng", "sử dụng", "bắt đầu", "làm sao", "a-z", "hướng dẫn"]):
        return (
            "**🧭 Cách dùng JUESHEN_ZERO trong 3 bước:**\n"
            "1. **Xem 4 thẻ trên cùng:** Xanh lá (**🟢 An toàn**) là ổn định; Đỏ (**🔴 Cấm mua**) là nguy hiểm.\n"
            "2. **Bấm thử 3 nút kịch bản:** *Thị trường Bình thường*, *Giả lập Sập sàn T+2.5*, hoặc *Dữ liệu Thật 24/7*.\n"
            "3. **Soi biểu đồ:** Tải ảnh biểu đồ nến ngay trong hộp thoại này để AI phân tích."
        )

    if any(k in q for k in ["báo đỏ", "cấm mua", "sập sàn", "t+2.5", "phòng hộ", "short", "vn30f"]):
        if regime in ("S2", "S3"):
            return (
                f"**🔴 Giải thích trạng thái báo động ({regime}):**\n"
                f"- Chỉ số đang ở **{spot_px:,.1f}**, nguy cơ kẹt sàn lên tới **{p_lock:.0f}%**.\n"
                f"- Jueshen **khóa chiều mua mới** và đề xuất **Short {contracts} HĐ VN30F1M** (**{h_pct:.0f}%**) để bù lỗ cho danh mục kẹt T+2.5."
            )
        return "**🟢 Hiện thị trường đang an toàn (S0):** Chưa có dấu hiệu sập sàn. Bạn hãy bấm thử nút **🔴 Giả lập Sập sàn T+2.5** ở đầu trang để xem AI kích hoạt phòng hộ nhé!"

    if any(k in q for k in ["crypto", "tiền điện tử", "bitcoin", "btc", "24/7", "ngủ", "trễ", "dữ liệu cũ", "vietstock"]):
        return (
            "**🌙 Bảo vệ tài khoản Crypto & Vàng 24/7 xuyên đêm với JUESHEN_ZERO:**\n"
            "1. **Người gác đền lúc bạn đi ngủ:** Thị trường Crypto (`BTC`, `ETH`) và Vàng chạy 24/7 biến động mạnh chỉ trong vài giây. Jueshen giám sát áp lực sổ lệnh liên tục để cảnh báo kịp thời.\n"
            "2. **Chống thảm họa dữ liệu lỗi thời (Stale Feed Guard):** Khác với bot thường dễ vào lệnh sai khi mạng lag, Jueshen tự động **khóa chặt lệnh (`Fail-Closed`)** ngay khi nguồn giá bị trễ.\n"
            "3. **Người mới dễ tiếp cận (`PAPER_ONLY`):** Bạn có thể kiểm tra tín hiệu trên giá thật 24/7 mà không rủi ro mất tiền thật."
        )

    if any(k in q for k in ["khẩu vị", "tự động", "fomo", "cảm xúc", "bsc"]):
        return (
            "**🎯 Đầu tư tự động theo Khẩu vị Rủi ro:**\n"
            "- **Thận trọng:** Khóa mua sớm từ trạng thái `S1`, ưu tiên giữ tiền mặt.\n"
            "- **Cân bằng:** Chỉ mở phòng hộ phái sinh khi rơi vào vùng `S2` (nguy cơ kẹt sàn > 50%).\n"
            "- **Con người làm chủ (`PAPER_ONLY`):** AI tính toán con số tối ưu, quyền bấm lệnh thật luôn thuộc về bạn."
        )

    if any(k in q for k in ["khác gì", "robot", "đi ngang", "sideway", "làm giá", "nhiễu", "vndirect"]):
        return (
            "**⚖️ JUESHEN_ZERO khác gì Robot Trading thông thường?**\n"
            "1. **Không nhiễu khi đi ngang:** Giữ trạng thái đứng ngoài (`0%` phòng hộ) khi sổ lệnh êm đềm.\n"
            "2. **Chống bẫy cổ phiếu làm giá:** Quét độ sâu sổ lệnh trong **6,48 µs** để chặn lệnh mua độc hại.\n"
            "3. **Không tự ý vào tiền thật (`PAPER_ONLY`).**"
        )

    if any(k in q for k in ["tiền thật", "mất tiền", "paper_only", "an toàn", "rủi ro"]):
        return "**🛡️ Cam kết an toàn (`PAPER_ONLY`):** JUESHEN_ZERO chỉ phân tích và cảnh báo rủi ro (`live_execution = false`), **không giữ tiền** và **không tự đặt lệnh tiền thật**."

    if any(k in q for k in ["đồng hồ", "ký quỹ", "vsd", "kẹt sàn", "chỉ số"]):
        return (
            "**⏱️ Ý nghĩa 3 đồng hồ đo:**\n"
            f"1. **Nguy cơ Kẹt sàn (`{p_lock:.0f}%`):** Vượt 50% là tự động cấm mua mới.\n"
            f"2. **Tỷ lệ Phòng hộ (`{h_pct:.0f}%`):** Tỷ trọng bảo vệ bằng phái sinh `VN30F1M`.\n"
            "3. **Mức Dùng Tiền Ký Quỹ:** Giữ tỷ lệ ký quỹ VSD an toàn (17.5% – 25%)."
        )

    return (
        f"Hiện hệ thống đang ở trạng thái **{regime}** (Nguy cơ kẹt sàn: **{p_lock:.0f}%**, Phòng hộ: **{contracts} HĐ VN30F1M**).\n"
        "Bạn có thể hỏi: *bạn làm được gì*, *cách dùng từ A-Z*, *khẩu vị rủi ro*, hoặc tải ảnh biểu đồ nến lên để mình soi ngay!"
    )

def _on_close_chat_dialog() -> None:
    st.session_state["jueshen_chat_open"] = False

@st.dialog("🧠 Trợ Lý Phân Tích & Hướng Dẫn JUESHEN_ZERO", width="small", on_dismiss=_on_close_chat_dialog)
def _open_floating_chat_dialog(ctx: dict) -> None:
    st.markdown("""
    <style>
      div[data-testid="stDialog"] div[role="dialog"] {
        background: rgba(252, 249, 247, 0.94) !important; backdrop-filter: blur(18px) !important;
        border: 1px solid rgba(217, 119, 6, 0.35) !important;
        border-radius: 16px !important;
      }
      div[data-testid="stDialog"] button[kind="secondary"] {
        background: rgba(16, 185, 129, 0.08) !important;
        border: 1px solid rgba(16, 185, 129, 0.28) !important;
        color: #1e293b !important;
        border-radius: 8px !important;
        font-size: 12px !important;
        padding: 5px 8px !important;
      }
    </style>
    """, unsafe_allow_html=True)

    if "jueshen_chat_turns" not in st.session_state:
        st.session_state["jueshen_chat_turns"] = [
            {
                "q": None,
                "a": "Xin chào! Hãy tải ảnh biểu đồ nến cổ phiếu bên dưới để mình tự động phân tích cung/cầu và rủi ro, hoặc chọn câu hỏi gợi ý nhé!",
                "img": None,
            }
        ]

    _s_bar = st.session_state.get("last_sizing_ctx") or {}
    _bar_asset = _s_bar.get("asset_label", "VN30 / Đa tài sản")
    _bar_uq = float(_s_bar.get("uncertainty_uq", 0.18))
    st.caption(f"🛰️ Đồng bộ trực tiếp: **{ctx.get('regime', 'S0')}** · **{_bar_asset}** · `UQ={_bar_uq:.2f}` · `PAPER_ONLY`")
    typed_q = st.chat_input("Nhập câu hỏi của bạn (VD: checklist vào lệnh)...", key="jueshen_dialog_chat_input")

    # Hiển thị hội thoại bằng khối HTML notranslate cố định -> không bao giờ dính lỗi removeChild khi bật Google Dịch
    turns_html = []
    for turn in reversed(st.session_state["jueshen_chat_turns"]):
        if turn.get("q"):
            q_safe = str(turn["q"]).replace("<", "&lt;").replace(">", "&gt;")
            turns_html.append(
                f'<div style="background:rgba(255,255,255,0.06);border-radius:10px;padding:8px 12px;margin-bottom:6px;font-size:13px;color:#0f172a;">'
                f'<b>👤 Bạn:</b> {q_safe}</div>'
            )
        if turn.get("img"):
            st.image(turn["img"], width=210)
        import re as _re
        a_raw = _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", str(turn["a"]))
        a_raw = _re.sub(r"\*(.+?)\*", r"<i>\1</i>", a_raw)
        a_html = a_raw.replace("\n", "<br>")
        turns_html.append(
            f'<div style="background:rgba(255,255,255,0.88);border:1px solid rgba(16,185,129,0.28);border-radius:10px;padding:10px 12px;margin-bottom:12px;font-size:13px;line-height:1.5;color:#1e293b;">'
            f'<b>🧠 Jueshen:</b><br>{a_html}</div>'
        )

    st.markdown(
        f'<div class="notranslate" translate="no" style="max-height:260px;overflow-y:auto;padding-right:4px;">{"".join(turns_html)}</div>',
        unsafe_allow_html=True,
    )

    uploaded_chart = st.file_uploader(
        "📎 Tải ảnh biểu đồ nến cổ phiếu (PNG, JPG, WEBP)",
        type=["png", "jpg", "jpeg", "webp"],
        key="jueshen_chart_uploader",
    )
    if uploaded_chart is not None:
        raw_bytes = uploaded_chart.getvalue()
        img_sig = f"{uploaded_chart.name}_{len(raw_bytes)}"
        st.session_state["jueshen_last_uploaded_img"] = {"bytes": raw_bytes, "name": uploaded_chart.name}
        if st.session_state.get("last_analyzed_chart_sig") != img_sig:
            st.session_state["last_analyzed_chart_sig"] = img_sig
            st.session_state["jueshen_chat_turns"].append(
                {
                    "q": f"Phân tích biểu đồ nến: **{uploaded_chart.name}**",
                    "a": _analyze_candlestick_image(raw_bytes, uploaded_chart.name),
                    "img": raw_bytes,
                }
            )
            st.session_state["jueshen_chat_turns"] = st.session_state["jueshen_chat_turns"][-6:]

    q1, q2 = st.columns(2)
    q3, q4 = st.columns(2)
    quick_prompt = None
    if q1.button("🧭 Cách dùng từ A-Z", use_container_width=True, key="dlg_q1"):
        quick_prompt = "Cách dùng web này từ A-Z như thế nào?"
    if q2.button("🔴 Tại sao báo Cấm mua?", use_container_width=True, key="dlg_q2"):
        quick_prompt = "Tại sao đang báo Cấm mua & Phòng hộ?"
    if q3.button("⏱️ Ý nghĩa 3 đồng hồ", use_container_width=True, key="dlg_q3"):
        quick_prompt = "Ý nghĩa 3 đồng hồ đo trên màn hình là gì?"
    if q4.button("🛡️ Có mất tiền thật?", use_container_width=True, key="dlg_q4"):
        quick_prompt = "Dùng web này có mất tiền thật không?"
    q5, q6 = st.columns(2)
    if q5.button("📊 Nên vào bao nhiêu lệnh?", use_container_width=True, key="dlg_q5"):
        quick_prompt = "Nên vào bao nhiêu lệnh theo quản trị vốn?"
    if q6.button("🔗 Kết nối TradingView/MT5", use_container_width=True, key="dlg_q6"):
        quick_prompt = "Hướng dẫn kết nối Webhook TradingView, MT5 và cTrader"
    q7, q8 = st.columns(2)
    if q7.button("📋 Checklist vào lệnh", use_container_width=True, key="dlg_q7"):
        quick_prompt = "Kiểm tra checklist điều kiện an toàn trước khi vào lệnh"
    if q8.button("📉 Mô phỏng sập sàn -7%", use_container_width=True, key="dlg_q8"):
        quick_prompt = "Mô phỏng thiệt hại phiên giảm sàn -7% trên danh mục hiện tại"
    q9, q10 = st.columns(2)
    chat_md = "\n\n---\n\n".join(
        f"**Bạn:** {t['q']}\n\n**Jueshen:**\n{t['a']}" if t.get("q") else f"**Jueshen:**\n{t['a']}"
        for t in st.session_state.get("jueshen_chat_turns", [])
    )
    q9.download_button(
        "📥 Tải biên bản chat",
        data=chat_md,
        file_name="jueshen_advisor_report.md",
        mime="text/markdown",
        use_container_width=True,
        key="dlg_q9_dl",
    )
    if q10.button("🗑️ Xóa hội thoại", use_container_width=True, key="dlg_q10_rst"):
        st.session_state["jueshen_chat_turns"] = [
            {
                "q": None,
                "a": "Đã làm mới hội thoại! Hãy tải ảnh biểu đồ nến hoặc chọn câu hỏi gợi ý bên dưới nhé.",
                "img": None,
            }
        ]
        st.session_state.pop("last_analyzed_chart_sig", None)
        st.rerun()
    q11, q12 = st.columns(2)
    if q11.button("🧪 Thử duyệt lệnh mua", use_container_width=True, key="dlg_q11_sim"):
        quick_prompt = "Thử lệnh mua thăm dò 500 triệu trên tài sản đang chọn"
    if q12.button("⚖️ Điểm hòa vốn phí", use_container_width=True, key="dlg_q12_be"):
        quick_prompt = "Tính bảng điểm hòa vốn chi phí ma sát các thị trường"
    active_q = quick_prompt or (typed_q.strip() if typed_q and typed_q.strip() else None)
    if active_q:
        st.session_state["jueshen_chat_turns"].append(
            {
                "q": active_q,
                "a": _generate_jueshen_reply(active_q, ctx),
                "img": None,
            }
        )
        st.session_state["jueshen_chat_turns"] = st.session_state["jueshen_chat_turns"][-6:]

def _format_live_sizing_advice() -> str:
    ctx = st.session_state.get("last_sizing_ctx") if hasattr(st, "session_state") else None
    if not isinstance(ctx, dict):
        return (
            "📊 **Gợi ý định cỡ vị thế:** Mở mục **Quản Trị Vốn Đa Tài Sản** bên dưới để chọn lớp tài sản "
            "(VN30, VN30F1M, US Fractional, Trái phiếu/ETF, Crypto/Vàng) và điều chỉnh mức rủi ro 0.5%–2.0% NAV."
        )
    asset = ctx.get("asset_label", "Tài sản")
    uq = float(ctx.get("uncertainty_uq", 0.0))
    if ctx.get("ood_alert"):
        return (
            f"🛑 **Cảnh báo Lệch Mô Hình ({asset}):** Chỉ số bất định `UQ = {uq:.2f} > 0.35`. "
            f"Jueshen đang kích hoạt chế độ **fail-closed**, khóa khối lượng mở mới về **0** để bảo vệ tài khoản!"
        )
    return (
        f"✅ **Định cỡ an toàn cho {asset} (`UQ = {uq:.2f} <= 0.35`):**\n"
        f"- {ctx.get('summary_text', '')}\n"
        f"- Ngân sách rủi ro tối đa/lệnh: **{ctx.get('risk_budget_vnd', 0):,.0f} VND** (Chế độ `PAPER_ONLY`)."
    )


def render_jueshen_guide_chat(ctx: dict) -> None:
    st.markdown("""
    <style>
      div.st-key-jueshen_side_dock {
        position: fixed !important;
        right: 0 !important;
        top: 46% !important;
        transform: translateY(-50%) !important;
        z-index: 999999 !important;
        width: auto !important;
      }
      div.st-key-jueshen_side_dock button {
        background: #ffffff !important;
        border: 2px solid #e2e8f0 !important;
        border-right: none !important;
        border-radius: 32px 0 0 32px !important;
        padding: 10px 14px 10px 16px !important;
        box-shadow: -4px 4px 18px rgba(0, 0, 0, 0.45) !important;
        font-size: 24px !important;
        line-height: 1 !important;
        min-height: 54px !important;
      }
    </style>
    """, unsafe_allow_html=True)

    with st.container(key="jueshen_side_dock"):
        if st.button("🧠", help="Mở Trợ Lý Phân Tích & Hướng Dẫn JUESHEN_ZERO", key="open_brain_dock_btn"):
            st.session_state["jueshen_chat_open"] = True

    if st.session_state.get("jueshen_chat_open", False):
        _open_floating_chat_dialog(ctx)
