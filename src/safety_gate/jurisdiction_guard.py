from __future__ import annotations

JURISDICTION_RULES: dict[str, dict] = {
    "VN_HOSE_VSD": {
        "regulator": "SSC_VN / VSD / MXV",
        "allowed_actions": {"BUY", "SELL", "HOLD", "REDUCE_ONLY", "SHORT_VN30F"},
        "blocked_instruments": {"CFD_FOREX", "UNLICENSED_CFD"},
        "max_leverage": 1.0,
    },
    "US_SEC_CASH": {
        "regulator": "SEC / FINRA (Cash Account)",
        "allowed_actions": {"BUY", "SELL", "HOLD", "REDUCE_ONLY"},
        "blocked_instruments": {"CFD_FOREX", "RETAIL_CFD"},
        "max_leverage": 1.0,
    },
    "GLOBAL_CRYPTO_247": {
        "regulator": "24/7 Digital Asset Guard",
        "allowed_actions": {"BUY", "SELL", "HOLD", "REDUCE_ONLY"},
        "blocked_instruments": set(),
        "max_leverage": 2.0,
    },
}

def validate_jurisdiction_compliance(jurisdiction_profile: str, action: str, instrument_type: str = 'SPOT') -> tuple[bool, str]:
    prof = (jurisdiction_profile or 'VN_HOSE_VSD').strip().upper()
    rule = JURISDICTION_RULES.get(prof)
    if not rule:
        return False, f'UNKNOWN_JURISDICTION_PROFILE:{prof}'
    inst = (instrument_type or 'SPOT').strip().upper()
    if inst in rule['blocked_instruments']:
        return False, f'JURISDICTION_BLOCKED_INSTRUMENT:{prof}:{inst}'
    act = (action or '').strip().upper()
    if act not in rule['allowed_actions']:
        return False, f'JURISDICTION_BLOCKED_ACTION:{prof}:{act}'
    return True, f'COMPLIANT:{prof}'
