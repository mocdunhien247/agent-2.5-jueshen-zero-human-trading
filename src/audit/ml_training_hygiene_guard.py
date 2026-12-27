from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class MlTrainingHygieneVerdict:
    approved: bool
    reason: str

def verify_ml_training_and_signal_hygiene(
    shuffle_enabled: bool,
    train_end_ts: float,
    test_start_ts: float,
    uses_raw_price_features: bool,
    predict_proba: float,
    min_proba_threshold: float = 0.62,
) -> MlTrainingHygieneVerdict:
    if shuffle_enabled:
        return MlTrainingHygieneVerdict(False, 'SHUFFLE_SPLIT_DATA_LEAKAGE_BLOCK')
    if not all(math.isfinite(x) for x in (train_end_ts, test_start_ts, predict_proba, min_proba_threshold)):
        return MlTrainingHygieneVerdict(False, 'CORRUPT_ML_HYGIENE_PARAMS_FAIL_CLOSED')
    if train_end_ts >= test_start_ts:
        return MlTrainingHygieneVerdict(False, 'CHRONOLOGICAL_SPLIT_OVERLAP_LEAKAGE_BLOCK')
    if uses_raw_price_features:
        return MlTrainingHygieneVerdict(False, 'RAW_PRICE_NON_STATIONARY_FEATURE_BLOCK')
    if predict_proba < min_proba_threshold:
        return MlTrainingHygieneVerdict(
            False,
            f'LOW_PROBA_NOISE_TRADE_BLOCK({predict_proba:.2f}<{min_proba_threshold:.2f})'
        )
    return MlTrainingHygieneVerdict(True, 'ML_TRAINING_AND_PROBA_HYGIENE_VERIFIED')
