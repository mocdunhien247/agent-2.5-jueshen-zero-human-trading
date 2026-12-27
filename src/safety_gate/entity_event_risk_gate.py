from __future__ import annotations

import math
from dataclasses import dataclass

_EXISTENTIAL_RISK_TOPICS = frozenset({
    "DEFAULT_INSOLVENCY",
    "EXCHANGE_HALT_DELISTING",
    "FRAUD_REGULATORY_SANCTION",
})

_MODERATE_RISK_TOPICS = frozenset({
    "EARNINGS_MISS",
    "DEBT_DOWNGRADE",
    "EXECUTIVE_DEPARTURE",
})

@dataclass(frozen=True)
class EntityEventRiskVerdict:
    approved_for_entry: bool
    entity_matched: bool
    position_scale: float
    risk_topic: str
    reason: str

def evaluate_entity_level_event_risk(
    target_symbol: str,
    attributed_symbol: str,
    entity_sentiment_score: float,
    risk_topic: str = "ROUTINE_OPERATION",
    confidence: float = 1.0,
) -> EntityEventRiskVerdict:
    tgt = (target_symbol or "").strip().upper()
    attr = (attributed_symbol or "").strip().upper()
    topic = (risk_topic or "ROUTINE_OPERATION").strip().upper()

    if not tgt or not math.isfinite(entity_sentiment_score) or not math.isfinite(confidence):
        return EntityEventRiskVerdict(False, False, 0.0, topic, "CORRUPT_ENTITY_EVENT_INPUT_FAIL_CLOSED")

    if abs(entity_sentiment_score) > 1.0 or confidence < 0.0 or confidence > 1.0:
        return EntityEventRiskVerdict(False, False, 0.0, topic, "OUT_OF_RANGE_ENTITY_SCORE_FAIL_CLOSED")

    if tgt != attr:
        return EntityEventRiskVerdict(
            False, False, 0.0, topic,
            f"ENTITY_SYMBOL_MISMATCH_BLOCK(target={tgt},attributed={attr or 'NONE'})"
        )

    if topic in _EXISTENTIAL_RISK_TOPICS and confidence >= 0.60:
        return EntityEventRiskVerdict(
            False, True, 0.0, topic,
            f"EXISTENTIAL_CORPORATE_RISK_BLOCK({topic})"
        )

    impact = entity_sentiment_score * confidence
    if topic in _MODERATE_RISK_TOPICS or impact <= -0.45:
        scale = 0.0 if impact <= -0.75 else 0.40
        return EntityEventRiskVerdict(
            scale > 0.0, True, scale, topic,
            f"ENTITY_RISK_THROTTLE(topic={topic},impact={impact:.2f})"
        )

    return EntityEventRiskVerdict(True, True, 1.0, topic, "ENTITY_EVENT_VERIFIED")
