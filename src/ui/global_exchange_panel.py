from __future__ import annotations
import time
import streamlit as st
from src.market_physics.global_exchange_registry import GLOBAL_EXCHANGES
from src.api.global_pretrade_router import GlobalPreTradeRouter

def render_global_exchange_hub() -> None:
    """Hiển thị Trung tâm Kiểm duyệt & Quy tắc Vi mô 7 Sàn Giao Dịch Toàn Cầu trên UI."""
    if "global_pretrade_router" not in st.session_state:
        st.session_state["global_pretrade_router"] = GlobalPreTradeRouter()
    router: GlobalPreTradeRouter = st.session_state["global_pretrade_router"]

    with st.expander("🌍 Trung Tâm Quy Tắc & Kiểm Duyệt Đa Sàn Toàn Cầu (US · EU · JP · HK · VN · CME · Crypto)", expanded=False):
        codes = list(GLOBAL_EXCHANGES.keys())
        sel_code = st.selectbox(
            "Chọn sở giao dịch toàn cầu để xem đặc điểm vi mô & thử duyệt lệnh:",
            options=codes,
            format_func=lambda c: f"{GLOBAL_EXCHANGES[c].region} [{c}]",
            key="global_ex_select",
        )
        spec = GLOBAL_EXCHANGES[sel_code]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Chu kỳ thanh toán", spec.settlement_cycle)
        c2.metric("Đơn vị lô chuẩn", f"{spec.lot_size} ({'Lẻ 0.01' if spec.allow_fractional else 'Chẵn lô'})")
        c3.metric("Đòn bẩy tối đa", f"{spec.max_retail_leverage:.1f}x")
        c4.metric("Giới hạn tốc độ", f"{spec.max_orders_per_sec} lệnh/giây")

        st.caption(f"**Cơ quan giám sát:** {spec.regulator} · **Cơ chế ngắt mạch:** {spec.circuit_breaker_rule}")
        st.info(f"💡 **Đặc thù vận hành:** {spec.special_microstructure_note}")

        col_a, col_b, col_c, col_d = st.columns(4)
        sym_in = col_a.text_input("Mã giao dịch", value="AAPL" if sel_code == "US_EQUITIES" else ("FPT" if sel_code == "VN_HOSE" else "BTCUSDT"), key="glb_sym")
        qty_in = col_b.number_input("Số lượng đặt", min_value=0.01, value=100.0, step=1.0, key="glb_qty")
        px_in = col_c.number_input("Giá đặt", min_value=0.01, value=100.0, step=1.0, key="glb_px")
        lev_in = col_d.number_input("Đòn bẩy (x)", min_value=1.0, max_value=10.0, value=1.0, step=0.5, key="glb_lev")

        if st.button("🛡️ Kiểm duyệt lệnh theo chuẩn sở giao dịch này", key="glb_verify_btn", use_container_width=True):
            res = router.evaluate_order(
                exchange_code=sel_code,
                symbol=sym_in,
                qty=qty_in,
                price=px_in,
                ref_price=px_in,
                leverage=lev_in,
                uncertainty_uq=0.16,
                now_sec=time.time(),
            )
            if res.approved:
                st.success(f"✅ **APPROVED (`{res.reason}`)** — Chuẩn **{res.regulator}** | Thanh toán **{res.settlement_cycle}** | Khối lượng chuẩn hóa: **`{res.normalized_qty}`**.")
            else:
                st.error(f"🛑 **BLOCKED (`{res.reason}`)** — Vi phạm quy tắc của **{res.regulator}**.")
