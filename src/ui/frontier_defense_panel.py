from __future__ import annotations
import json
import time
import streamlit as st
from src.api.frontier_defense_orchestrator import UnifiedFrontierDefenseOrchestrator

def render_frontier_defense_lab() -> None:
    """Hiển thị Trung Tâm Phòng Thủ Tối Cao v8.0.0 (ZKP · Post-Quantum Merkle · Reflex Stealth · Self-Healing Black-Box)."""
    if "frontier_orchestrator" not in st.session_state:
        st.session_state["frontier_orchestrator"] = UnifiedFrontierDefenseOrchestrator()
    orch: UnifiedFrontierDefenseOrchestrator = st.session_state["frontier_orchestrator"]

    with st.expander("🧬 Kiến Trúc Tối Cao v8.0: Chứng Thực ZKP · Merkle Hậu Lượng Tử · Phản Xạ Ẩn Danh · Hộp Đen Tự Chữa Lành", expanded=False):
        st.caption(
            "Chuẩn phòng thủ định chế tối cao: Mật mã kháng lượng tử SHA-512 Merkle Tree + Chứng thực ZKP không lộ Alpha + "
            "Hấp thụ phản xạ chống săn thanh khoản (Stealth Jitter) + Hộp Đen Phản Thực Tế tự siết ngưỡng."
        )
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Ngưỡng UQ tự chữa lành", f"{orch.blackbox.active_uq_cap:.3f}", delta=f"Trần gốc: {orch.blackbox.human_max_uq_cap:.2f}")
        m2.metric("Ngưỡng Mirage tự chữa lành", f"{orch.blackbox.active_mirage_cap:.3f}", delta=f"Trần gốc: {orch.blackbox.human_max_mirage_cap:.2f}")
        m3.metric("Vốn đã cứu (Hộp Đen)", f"${orch.blackbox.cumulative_capital_saved_usd:,.2f}")
        m4.metric("Cây Merkle SHA-512", f"{len(orch.pq_vault._leaves)} lá")

        pq_root = orch.pq_vault.compute_merkle_root()
        st.code(f"POST-QUANTUM MERKLE ROOT (SHA-512): {pq_root[:64]}...", language="text")

        c1, c2, c3 = st.columns(3)
        if c1.button("🟢 Lệnh Sạch -> Cấp ZKP + Merkle SHA-512", key="btn_sim_zkp", use_container_width=True):
            res = orch.process_order_through_frontier_shield(
                exchange_code="US_EQUITIES",
                symbol="NVDA",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=50_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v8.0-Sovereign", "edge_bps": 19.5},
                spot_price_jump_pct=0.25,
                perp_or_futures_jump_pct=0.28,
                order_cancel_rate_pct=22.0,
                real_executed_volume_ratio=0.80,
                uncertainty_uq=0.14,
            )
            if res.approved and res.zk_proof and res.pq_merkle_receipt:
                st.success(
                    f"✅ **CẤP CHỨNG CHỈ ZKP (`{res.zk_proof.proof_id}`) & MERKLE LEAF #{res.pq_merkle_receipt.leaf_index}** — "
                    f"Chế độ khớp: `{res.reflex_plan.execution_mode}` | Lộ bí mật chiến lược: **`False`**."
                )

        if c2.button("🟡 Nhiễu Động Nhẹ -> Phản Xạ Ẩn Danh (Stealth)", key="btn_sim_stealth", use_container_width=True):
            res = orch.process_order_through_frontier_shield(
                exchange_code="EU_XETRA_EURONEXT",
                symbol="ASML",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=80_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v8.0-Sovereign", "edge_bps": 16.0},
                spot_price_jump_pct=0.20,
                perp_or_futures_jump_pct=0.95,
                order_cancel_rate_pct=62.0,
                real_executed_volume_ratio=0.42,
                uncertainty_uq=0.22,
            )
            if res.approved:
                st.warning(
                    f"🛡️ **KÍCH HOẠT PHẢN XẠ ẨN DANH (`{res.reflex_plan.execution_mode}`)** — "
                    f"Tự động giảm quy mô còn **`{res.reflex_plan.adjusted_qty_ratio*100:.0f}%`**, chia thành **`{res.reflex_plan.stealth_slice_count}` lát** "
                    f"với độ trễ nhiễu **`{res.reflex_plan.anti_hunting_jitter_ms} ms`** để đánh lạc hướng bot săn thanh khoản."
                )

        if c3.button("🔴 Bẫy Thanh Khoản -> Hộp Đen Tự Chữa Lành", key="btn_sim_mirage", use_container_width=True):
            res = orch.process_order_through_frontier_shield(
                exchange_code="GLOBAL_CRYPTO_247",
                symbol="BTCUSDT",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=120_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v8.0-Sovereign", "edge_bps": 22.0},
                spot_price_jump_pct=0.08,
                perp_or_futures_jump_pct=1.85,
                order_cancel_rate_pct=94.0,
                real_executed_volume_ratio=0.06,
                uncertainty_uq=0.16,
            )
            if not res.approved and res.blackbox_record:
                bb = res.blackbox_record
                st.error(
                    f"🛑 **HỘP ĐEN CHẶN BẪY (`{bb.record_id}`)** — Cứu được **`${bb.capital_saved_usd:,.2f}`** | "
                    f"Tự siết ngưỡng Mirage xuống **`{bb.self_healed_mirage_cap:.3f}`**."
                )

        audit_bundle = {
            "system": "JUESHEN_ZERO_v8.0_SOVEREIGN_POST_QUANTUM_EDITION",
            "post_quantum_merkle_root_sha512": pq_root,
            "merkle_tree_leaf_count": len(orch.pq_vault._leaves),
            "active_self_healed_uq_cap": orch.blackbox.active_uq_cap,
            "active_self_healed_mirage_cap": orch.blackbox.active_mirage_cap,
            "cumulative_capital_saved_usd": round(orch.blackbox.cumulative_capital_saved_usd, 2),
            "blackbox_records": [
                {
                    "record_id": r.record_id,
                    "exchange": r.exchange_code,
                    "symbol": r.symbol,
                    "reason": r.blocked_reason,
                    "capital_saved_usd": r.capital_saved_usd,
                    "forensic_seal_sha256": r.forensic_seal_sha256,
                }
                for r in orch.blackbox.records[-10:]
            ],
        }
        st.download_button(
            "📥 Tải Chứng Chỉ Kiểm Toán Hậu Lượng Tử SHA-512 & Hộp Đen Phản Thực Tế (JSON)",
            data=json.dumps(audit_bundle, ensure_ascii=False, indent=2),
            file_name="jueshen_v8_sovereign_pq_merkle_certificate.json",
            mime="application/json",
            key="dl_zkp_blackbox_cert",
            use_container_width=True,
        )
