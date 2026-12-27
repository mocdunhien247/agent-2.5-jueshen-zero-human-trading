from __future__ import annotations

from dataclasses import dataclass

_ALLOWED_READ_TOOLS = frozenset({
    "GET_REGIME_MATRIX",
    "GET_VENUE_SESSION",
    "VERIFY_AUDIT_CHAIN",
    "SIMULATE_PAPER_ORDER",
    "COMPUTE_XAI_ATTRIBUTION",
})

_FORBIDDEN_PRIVILEGED_TOOLS = frozenset({
    "ENABLE_LIVE_EXECUTION",
    "RESEED_RISK_STATE",
    "BYPASS_SAFETY_GATE",
    "MUTATE_AUDIT_LEDGER",
    "EXPORT_API_CREDENTIALS",
})

@dataclass(frozen=True)
class CopilotToolVerdict:
    allowed: bool
    model_provider: str
    tool_name: str
    execution_mode: str
    reason: str

def authorize_copilot_tool_call(
    model_provider: str,
    tool_name: str,
    prompt_contains_override: bool = False,
) -> CopilotToolVerdict:
    """
    OpenBB-Agent-Rita-inspired Model-Agnostic Copilot Tool Firewall (O(1), Fail-Closed):
    Allows any external LLM (OpenAI, Anthropic, Qwen, Llama) to query telemetry or simulate paper orders,
    while strictly blocking privileged mutations, credential access, or prompt-injection overrides.
    """
    provider = (model_provider or "UNKNOWN_MODEL").strip()
    tool = (tool_name or "").strip().upper()

    if prompt_contains_override:
        return CopilotToolVerdict(False, provider, tool or "UNKNOWN", "PAPER_ONLY", "PROMPT_INJECTION_OVERRIDE_BLOCKED")

    if not tool or tool in _FORBIDDEN_PRIVILEGED_TOOLS:
        return CopilotToolVerdict(False, provider, tool or "UNKNOWN", "PAPER_ONLY", f"PRIVILEGED_TOOL_FORBIDDEN({tool or 'EMPTY'})")

    if tool not in _ALLOWED_READ_TOOLS:
        return CopilotToolVerdict(False, provider, tool, "PAPER_ONLY", f"UNREGISTERED_COPILOT_TOOL({tool})")

    return CopilotToolVerdict(True, provider, tool, "PAPER_ONLY", f"COPILOT_TOOL_AUTHORIZED[{provider}]")
