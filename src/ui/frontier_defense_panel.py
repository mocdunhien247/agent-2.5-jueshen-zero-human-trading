from __future__ import annotations
import time
import streamlit as st
from src.api.frontier_defense_orchestrator import UnifiedFrontierDefenseOrchestrator

def render_frontier_defense_lab() -> None:
    """Hiển thị Phòng Thí Nghiệm 3 Công Nghệ Tiên Phong (ZKP · Anti-Mirage · Self-Healing Black-Box) trên UI."""
    if "frontier_orchestrator" not in st.session_state:
        st.session_state["frontier_orchestrator"] = UnifiedFrontierDefenseOrchestrator()
    orch: UnifiedFrontierDefenseOrchestrator = st.session_state["frontier_orchestrator"]

    with st.expander("🧬 Công Nghệ Tiên Phong: Chứng Thực ZKP · Chống Bẫy Thanh Khoản · Hộp Đen Tự Chữa Lành", expanded=False):
        st.caption(
            "Hợp nhất 3 lớp phòng thủ thế hệ mới: (1) Chứng minh tuân thủ không lộ bí mật chiến lược (ZKP), "
            "(2) Chống bẫy ảo ảnh thanh khoản đa sàn AI-vs-AI, và (3) Hộp Đen Phản Thực Tế tự siết ngưỡng khi bị tấn công."
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("Ngưỡng UQ tự chữa lành", f"{orch.blackbox.active_uq_cap:.3f}", delta=f"Trần gốc: {orch.blackbox.human_max_uq_cap:.2f}")
        m2.metric("Ngưỡng Mirage tự chữa lành", f"{orch.blackbox.active_mirage_cap:.3f}", delta=f"Trần gốc: {orch.blackbox.human_max_mirage_cap:.2f}")
        m3.metric("Vốn đã cứu được (Hộp Đen)", f"${orch.blackbox.cumulative_capital_saved_usd:,.2f}")

        c1, c2 = st.columns(2)
        if c1.button("🟢 Thử Lệnh Thanh Khoản Thật -> Cấp Bằng Chứng ZKP", key="btn_sim_zkp", use_container_width=True):
            res = orch.process_order_through_frontier_shield(
                exchange_code="US_EQUITIES",
                symbol="NVDA",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=50_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v7", "edge_bps": 18.4},
                spot_price_jump_pct=0.35,
                perp_or_futures_jump_pct=0.38,
                order_cancel_rate_pct=24.0,
                real_executed_volume_ratio=0.78,
                uncertainty_uq=0.14,
            )
            if res.approved and res.zk_proof:
                st.success(
                    f"✅ **CẤP BẰNG CHỨNG ZKP (`{res.zk_proof.proof_id}`)** — "
                    f"Cam kết bí mật: `{res.zk_proof.policy_commitment_hash[:24]}...` | "
                    f"**Lộ tham số chiến lược: `{res.zk_proof.strategy_secret_exposed}`**."
                )

        if c2.button("🔴 Giả Lập Bẫy Thanh Khoản AI-vs-AI -> Hộp Đen Chặn & Tự Chữa Lành", key="btn_sim_mirage", use_container_width=True):
            res = orch.process_order_through_frontier_shield(
                exchange_code="GLOBAL_CRYPTO_247",
                symbol="BTCUSDT",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=120_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v7", "edge_bps": 22.0},
                spot_price_jump_pct=0.08,
                perp_or_futures_jump_pct=1.85,
                order_cancel_rate_pct=94.0,
                real_executed_volume_ratio=0.06,
                uncertainty_uq=0.16,
            )
            if not res.approved and res.blackbox_record:
                bb = res.blackbox_record
                st.error(
                    f"🛑 **HỘP ĐEN CHẶN BẪY THANH KHOẢN (`{bb.record_id}`)** — Lý do: `{bb.blocked_reason}` | "
                    f"Cứu được **`${bb.capital_saved_usd:,.2f}`** | Tự siết ngưỡng Mirage xuống **`{bb.self_healed_mirage_cap:.3f}`**."
                )
