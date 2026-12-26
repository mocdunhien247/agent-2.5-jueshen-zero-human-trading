from __future__ import annotations
import json
import time
import streamlit as st
from src.api.frontier_defense_orchestrator import UnifiedFrontierDefenseOrchestrator
from src.safety_gate.byzantine_quorum_council import ByzantineMultiAgentCouncil
from src.risk.quantum_cvar_manifold import optimize_quantum_cvar_manifold

def render_frontier_defense_lab() -> None:
    """Hiển thị Trung Tâm Điều Hành Tối Cao JUESHEN_ZERO v9.0.0 (BFT 4/5 · Quantum CVaR · ZKP · Post-Quantum Merkle · Self-Healing Black-Box)."""
    if "frontier_orchestrator" not in st.session_state or not hasattr(st.session_state["frontier_orchestrator"], "pq_vault"):
        st.session_state["frontier_orchestrator"] = UnifiedFrontierDefenseOrchestrator()
    if "bft_council" not in st.session_state:
        st.session_state["bft_council"] = ByzantineMultiAgentCouncil()

    orch: UnifiedFrontierDefenseOrchestrator = st.session_state["frontier_orchestrator"]
    council: ByzantineMultiAgentCouncil = st.session_state["bft_council"]

    with st.expander("🌌 Kiến Trúc Đỉnh Cao Singularity v100.0.0: Đồng Thuận Byzantine 4/5 · Tối Ưu Lượng Tử CVaR · Merkle Hậu Lượng Tử · ZKP", expanded=False):
        st.caption(
            "Hợp nhất 5 trụ cột công nghệ siêu tốc (< 1.0 ms): "
            "(1) Hội đồng đồng thuận chống lỗi Byzantine 4/5, (2) Tối ưu phân bổ vốn luyện kim lượng tử O(N) CVaR 99%, "
            "(3) Cây kiểm toán kháng lượng tử SHA-512 Merkle Inclusion Proof, (4) Chứng thực ZKP không lộ Alpha, và (5) Hộp Đen Tự Chữa Lành."
        )
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Ngưỡng UQ tự chữa lành", f"{orch.blackbox.active_uq_cap:.3f}", delta=f"Trần gốc: {orch.blackbox.human_max_uq_cap:.2f}")
        m2.metric("Ngưỡng Mirage tự chữa lành", f"{orch.blackbox.active_mirage_cap:.3f}", delta=f"Trần gốc: {orch.blackbox.human_max_mirage_cap:.2f}")
        m3.metric("Vốn đã cứu (Hộp Đen)", f"${orch.blackbox.cumulative_capital_saved_usd:,.2f}")
        m4.metric("Cây Merkle SHA-512", f"{len(orch.pq_vault._leaves)} lá")

        pq_root = orch.pq_vault.compute_merkle_root()
        st.code(f"POST-QUANTUM MERKLE ROOT (SHA-512): {pq_root[:64]}...", language="text")

        c1, c2, c3, c4 = st.columns(4)
        if c1.button("🟢 Lệnh Sạch -> ZKP + Merkle SHA-512", key="btn_sim_zkp", use_container_width=True):
            t0 = time.perf_counter()
            res = orch.process_order_through_frontier_shield(
                exchange_code="US_EQUITIES",
                symbol="NVDA",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=50_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v9.0-Quantum-BFT", "edge_bps": 21.0},
                spot_price_jump_pct=0.25,
                perp_or_futures_jump_pct=0.28,
                order_cancel_rate_pct=22.0,
                real_executed_volume_ratio=0.80,
                uncertainty_uq=0.14,
            )
            dt_us = (time.perf_counter() - t0) * 1e6
            if res.approved and res.zk_proof and res.pq_merkle_receipt:
                st.success(
                    f"✅ **CẤP ZKP (`{res.zk_proof.proof_id}`) & MERKLE LEAF #{res.pq_merkle_receipt.leaf_index}** trong **`{dt_us:.1f} µs`** — "
                    f"Chế độ: `{res.reflex_plan.execution_mode}` | Lộ Alpha: **`False`**."
                )

        if c2.button("🟡 Nhiễu Nhẹ -> Phản Xạ Ẩn Danh", key="btn_sim_stealth", use_container_width=True):
            t0 = time.perf_counter()
            res = orch.process_order_through_frontier_shield(
                exchange_code="EU_XETRA_EURONEXT",
                symbol="ASML",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=80_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v9.0-Quantum-BFT", "edge_bps": 16.0},
                spot_price_jump_pct=0.20,
                perp_or_futures_jump_pct=0.95,
                order_cancel_rate_pct=62.0,
                real_executed_volume_ratio=0.42,
                uncertainty_uq=0.22,
            )
            dt_us = (time.perf_counter() - t0) * 1e6
            if res.approved:
                st.warning(
                    f"🛡️ **PHẢN XẠ ẨN DANH (`{res.reflex_plan.execution_mode}`)** trong **`{dt_us:.1f} µs`** — "
                    f"Giảm quy mô còn **`{res.reflex_plan.adjusted_qty_ratio*100:.0f}%`**, chia **`{res.reflex_plan.stealth_slice_count}` lát** "
                    f"với độ trễ nhiễu **`{res.reflex_plan.anti_hunting_jitter_ms} ms`**."
                )

        if c3.button("🔴 Bẫy Thanh Khoản -> Hộp Đen Chặn", key="btn_sim_mirage", use_container_width=True):
            t0 = time.perf_counter()
            res = orch.process_order_through_frontier_shield(
                exchange_code="GLOBAL_CRYPTO_247",
                symbol="BTCUSDT",
                public_order_id=f"ORD-{int(time.time())}",
                order_notional_usd=120_000.0,
                secret_strategy_params={"alpha_model": "Jueshen-v9.0-Quantum-BFT", "edge_bps": 22.0},
                spot_price_jump_pct=0.08,
                perp_or_futures_jump_pct=1.85,
                order_cancel_rate_pct=94.0,
                real_executed_volume_ratio=0.06,
                uncertainty_uq=0.16,
            )
            dt_us = (time.perf_counter() - t0) * 1e6
            if not res.approved and res.blackbox_record:
                bb = res.blackbox_record
                st.error(
                    f"🛑 **HỘP ĐEN CHẶN BẪY (`{bb.record_id}`)** trong **`{dt_us:.1f} µs`** — Cứu được **`${bb.capital_saved_usd:,.2f}`** | "
                    f"Tự siết ngưỡng Mirage xuống **`{bb.self_healed_mirage_cap:.3f}`**."
                )

        if c4.button("⚛️ Hội Đồng BFT 4/5 & Tối Ưu Lượng Tử", key="btn_sim_bft_quantum", use_container_width=True):
            t0 = time.perf_counter()
            bft = council.deliberate(
                order_id=f"BFT-{int(time.time())}",
                uncertainty_uq=0.15,
                spread_bps=12.0,
                mirage_score=0.18,
                projected_cvar_99_pct=2.8,
                regulatory_compliant=True,
            )
            q_alloc = optimize_quantum_cvar_manifold(
                expected_returns_pct={"US_NVDA": 14.5, "VN_FPT": 16.0, "EU_ASML": 12.0, "GOLD_PAXG": 8.5},
                volatilities_pct={"US_NVDA": 24.0, "VN_FPT": 19.0, "EU_ASML": 21.0, "GOLD_PAXG": 11.0},
                stress_correlation=0.65,
                max_single_asset_weight=0.40,
            )
            dt_ms = (time.perf_counter() - t0) * 1e3
            st.info(
                f"⚛️ **Đồng thuận `{bft.reason}`** & **Tối ưu Lượng Tử CVaR 99% (`{q_alloc.portfolio_cvar_99_pct}%`)** hoàn tất trong **`{dt_ms:.3f} ms`** | "
                f"Trọng số tối ưu: `{q_alloc.weights}`."
            )

        inclusion_sample = orch.pq_vault.generate_inclusion_proof(len(orch.pq_vault._leaves) - 1) if orch.pq_vault._leaves else None
        audit_bundle = {
            "system": "JUESHEN_ZERO_v100.0.0_SOVEREIGN_SINGULARITY_EDITION",
            "post_quantum_merkle_root_sha512": pq_root,
            "merkle_tree_leaf_count": len(orch.pq_vault._leaves),
            "latest_merkle_inclusion_proof": inclusion_sample,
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
            "📥 Tải Chứng Chỉ Kiểm Toán Hậu Lượng Tử v100.0.0, Merkle Inclusion Proof & Hộp Đen (JSON)",
            data=json.dumps(audit_bundle, ensure_ascii=False, indent=2),
            file_name="jueshen_v9_quantum_byzantine_sovereign_certificate.json",
            mime="application/json",
            key="dl_zkp_blackbox_cert",
            use_container_width=True,
        )
