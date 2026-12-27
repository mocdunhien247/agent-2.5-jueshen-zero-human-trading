from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Iterable, Optional

@dataclass(frozen=True)
class NewsSignalItem:
    headline: str
    sentiment_score: float       # [-1.0, +1.0]
    confidence: float            # [0.0, 1.0]
    source_tier: int             # 1 = Institutional (Bloomberg/Reuters/Exchange), 2 = Mainstream, 3 = Social/Reddit
    event_effective_utc_ms: float
    time_precision: str = "minute"  # "minute" | "day"

@dataclass(frozen=True)
class SentimentShockVerdict:
    allow_new_longs: bool
    position_scale: float
    escalated_regime_hint: str
    unique_corroborating_sources: int
    reason: str

_TIER_WEIGHTS = {1: 1.0, 2: 0.70, 3: 0.35}

def _normalize_headline_hash(text: str) -> str:
    cleaned = " ".join((text or "").strip().lower().split())
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:16]

def evaluate_multisource_news_shock(
    signals: Iterable[NewsSignalItem],
    decision_utc_ms: float,
    max_news_age_ms: float = 300_000.0,
) -> SentimentShockVerdict:
    """
    Brianferrell787/financial-news-multisource-inspired News Shock Gate (O(N), Fail-Closed):
    1. Enforces Trading-Date Anchor causality (blocks items whose effective trading timestamp > decision_utc_ms).
    2. Deduplicates syndicated headlines across subsets via normalized SHA-256 fingerprint.
    3. Weights institutional Tier-1 sources higher than Tier-3 social noise.
    """
    if not math.isfinite(decision_utc_ms) or decision_utc_ms <= 0.0:
        return SentimentShockVerdict(False, 0.0, "S3", 0, "INVALID_DECISION_TIMESTAMP_FAIL_CLOSED")

    seen_fingerprints: set[str] = set()
    weighted_scores: list[float] = []
    tier1_panic_hits = 0

    for item in signals:
        if not all(math.isfinite(x) for x in (item.sentiment_score, item.confidence, item.event_effective_utc_ms)):
            return SentimentShockVerdict(False, 0.0, "S3", 0, "CORRUPT_NEWS_ITEM_FAIL_CLOSED")
        if not (-1.0 <= item.sentiment_score <= 1.0) or not (0.0 <= item.confidence <= 1.0):
            return SentimentShockVerdict(False, 0.0, "S3", 0, "OUT_OF_RANGE_NEWS_SCORE_FAIL_CLOSED")

        # Causality / Trading-Date Anchor check (prevents look-ahead or unanchored day-level leakage)
        if item.event_effective_utc_ms > decision_utc_ms:
            return SentimentShockVerdict(False, 0.0, "S3", 0, "FUTURE_ANCHORED_NEWS_LEAK_FAIL_CLOSED")

        age_ms = decision_utc_ms - item.event_effective_utc_ms
        if age_ms > max_news_age_ms:
            continue

        fp = _normalize_headline_hash(item.headline)
        if fp in seen_fingerprints:
            continue
        seen_fingerprints.add(fp)

        w = _TIER_WEIGHTS.get(item.source_tier, 0.35)
        impact = item.sentiment_score * item.confidence * w
        weighted_scores.append(impact)
        if item.source_tier == 1 and item.sentiment_score * item.confidence <= -0.75:
            tier1_panic_hits += 1

    unique_count = len(weighted_scores)
    if unique_count == 0:
        return SentimentShockVerdict(True, 1.0, "S0", 0, "NO_ACTIVE_FRESH_NEWS")

    avg_impact = sum(weighted_scores) / unique_count
    if tier1_panic_hits >= 1 or (avg_impact <= -0.65 and unique_count >= 2):
        return SentimentShockVerdict(False, 0.0, "S2", unique_count, f"INSTITUTIONAL_NEWS_SHOCK_LOCK(impact={avg_impact:.2f})")

    if avg_impact <= -0.35:
        return SentimentShockVerdict(True, 0.50, "S1", unique_count, f"NEGATIVE_NEWS_THROTTLE(impact={avg_impact:.2f})")

    if avg_impact >= 0.75:
        return SentimentShockVerdict(True, 0.65, "S1", unique_count, f"EUPHORIC_HEADLINE_FOMO_CAP(impact={avg_impact:.2f})")

    return SentimentShockVerdict(True, 1.0, "S0", unique_count, "NOMINAL_MULTISOURCE_NEWS")

def evaluate_external_finllm_sentiment(
    sentiment_score: Optional[float],
    confidence: Optional[float],
    news_age_sec: Optional[float],
    corroborating_sources: int = 1,
    max_news_age_sec: float = 300.0,
) -> SentimentShockVerdict:
    """Backward-compatible wrapper preserving existing FinLLM advisory interface."""
    if any(v is None or not math.isfinite(v) for v in (sentiment_score, confidence, news_age_sec)):
        return SentimentShockVerdict(False, 0.0, "S3", 0, "CORRUPTED_FINLLM_SIGNAL_FAIL_CLOSED")
    if not (-1.0 <= sentiment_score <= 1.0) or not (0.0 <= confidence <= 1.0) or news_age_sec < 0.0:
        return SentimentShockVerdict(False, 0.0, "S3", 0, "OUT_OF_RANGE_FINLLM_SIGNAL_FAIL_CLOSED")
    if news_age_sec > max_news_age_sec:
        return SentimentShockVerdict(True, 0.75, "S0", 0, f"STALE_FINLLM_SIGNAL_IGNORED({news_age_sec:.0f}s)")

    now_ms = 1_700_000_000_000.0
    items = [
        NewsSignalItem(
            headline=f"finllm_signal_{i}",
            sentiment_score=sentiment_score,
            confidence=confidence,
            source_tier=1 if corroborating_sources >= 2 else 2,
            event_effective_utc_ms=now_ms - news_age_sec * 1000.0,
        )
        for i in range(max(1, corroborating_sources))
    ]
    return evaluate_multisource_news_shock(items, decision_utc_ms=now_ms, max_news_age_ms=max_news_age_sec * 1000.0)
