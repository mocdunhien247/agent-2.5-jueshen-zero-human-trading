from __future__ import annotations

from typing import Any, Dict

def render_deterministic_audit_brief(
    venue: str,
    symbol: str,
    decision_status: str,
    lock_reason: str,
    record_hash_sha256: str,
    xai_attribution_pct: Dict[str, float],
    execution_mode: str = "PAPER_ONLY",
) -> str:
    """
    FinGPT-RAG-inspired Deterministic Forensic Narrator (Zero-Hallucination Template):
    Synthesizes SHA-256 audit hashes and XAI attribution weights into a regulator-ready brief
    without invoking stochastic generative LLMs on sensitive risk numbers.
    """
    top_factor = "none"
    top_weight = 0.0
    if xai_attribution_pct:
        top_factor, top_weight = max(xai_attribution_pct.items(), key=lambda kv: kv[1])

    short_hash = (record_hash_sha256 or "UNHASHED")[:16]
    return (
        f"[{execution_mode}] Venue={venue} | Symbol={symbol} | Status={decision_status} | "
        f"Reason={lock_reason} | PrimaryRiskDriver={top_factor}({top_weight:.1f}%) | "
        f"SHA256={short_hash}..."
    )
