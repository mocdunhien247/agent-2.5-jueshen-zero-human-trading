from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class SentimentShockVerdict:
    allow_new_longs: bool
    position_scale: float
    escalated_regime_hint: str  # "S0" | "S1" | "S2" | "S3"
    reason: str

def evaluate_external_finllm_sentiment(
    sentiment_score: Optional[float],      # [-1.0 (extreme panic), +1.0 (extreme euphoria)]
    confidence: Optional[float],           # [0.0, 1.0]
    news_age_sec: Optional[float],         # Age of the FinGPT/NLP signal in seconds
    corroborating_sources: int = 1,
    max_news_age_sec: float = 300.0,
) -> SentimentShockVerdict:
    """
    FinGPT-inspired Supervisory Sentiment Shock Gate (O(1), Fail-Closed):
    Consumes external FinLLM sentiment scores as untrusted advisory votes.
    - Missing/corrupt or stale sentiment signals fail-closed to neutral/defensive bounds.
    - Corroborated extreme negative news shocks (<= -0.75) block new longs and escalate regime.
    """
    if any(v is None or not math.isfinite(v) for v in (sentiment_score, confidence, news_age_sec)):
        return SentimentShockVerdict(False, 0.0, "S3", "CORRUPTED_FINLLM_SIGNAL_FAIL_CLOSED")

    if not (-1.0 <= sentiment_score <= 1.0) or not (0.0 <= confidence <= 1.0) or news_age_sec < 0.0:
        return SentimentShockVerdict(False, 0.0, "S3", "OUT_OF_RANGE_FINLLM_SIGNAL_FAIL_CLOSED")

    if news_age_sec > max_news_age_sec:
        return SentimentShockVerdict(True, 0.75, "S0", f"STALE_FINLLM_SIGNAL_IGNORED({news_age_sec:.0f}s)")

    effective_impact = sentiment_score * confidence
    if effective_impact <= -0.70 and corroborating_sources >= 2:
        return SentimentShockVerdict(False, 0.0, "S2", f"CORROBORATED_NEGATIVE_NEWS_SHOCK({effective_impact:.2f})")

    if effective_impact <= -0.45:
        return SentimentShockVerdict(True, 0.50, "S1", f"MODERATE_NEGATIVE_SENTIMENT_THROTTLE({effective_impact:.2f})")

    if effective_impact >= 0.85:
        # Guard against FOMO / euphoric pump traps
        return SentimentShockVerdict(True, 0.65, "S1", f"EUPHORIA_FOMO_CAP({effective_impact:.2f})")

    return SentimentShockVerdict(True, 1.0, "S0", "NOMINAL_SENTIMENT")
