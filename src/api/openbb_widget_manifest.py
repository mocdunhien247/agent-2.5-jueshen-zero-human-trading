from __future__ import annotations

from typing import Any, Dict

def build_jueshen_widget_manifest(version: str = "v105.0.0") -> Dict[str, Any]:
    """
    OpenBB-backends-inspired Widget Manifest Schema (/v1/widgets.json):
    Exposes JUESHEN_ZERO risk telemetry panels in a standard, read-only institutional widget contract.
    """
    return {
        "service": "JUESHEN_ZERO_PRE_ACTION_FIREWALL",
        "version": version,
        "execution_mode": "PAPER_ONLY",
        "live_execution": False,
        "widgets": {
            "regime_state_matrix": {
                "name": "S0-S3 Market Regime & T+2.5 Hedge Matrix",
                "endpoint": "/v1/telemetry/regime-matrix",
                "type": "table",
                "refresh_interval_ms": 1000,
                "read_only": True,
            },
            "global_19_exchanges_health": {
                "name": "19 Global Exchanges Isolation & Session Clock",
                "endpoint": "/v1/telemetry/global-venues",
                "type": "table",
                "refresh_interval_ms": 2000,
                "read_only": True,
            },
            "xai_risk_attribution": {
                "name": "Deterministic Shapley Risk Attribution (XAI)",
                "endpoint": "/v1/telemetry/xai-attribution",
                "type": "chart",
                "refresh_interval_ms": 1000,
                "read_only": True,
            },
            "forensic_audit_chain": {
                "name": "SHA-256 Tamper-Evident Audit Ledger",
                "endpoint": "/v1/audit/verify",
                "type": "metric",
                "refresh_interval_ms": 5000,
                "read_only": True,
            },
        },
    }
