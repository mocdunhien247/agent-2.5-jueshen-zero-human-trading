from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class LifecycleHookVerdict:
    approved: bool
    failed_rules: tuple[str, ...]
    execution_mode: str
    reason: str

def evaluate_five_immutable_trading_rules(
    risk_before_return_checked: bool,
    backtest_before_deploy_passed: bool,
    overfitting_deflated_sharpe_checked: bool,
    data_integrity_verified: bool,
    execution_costs_modeled: bool,
) -> LifecycleHookVerdict:
    checks = (
        ('RULE_1_RISK_BEFORE_RETURN', bool(risk_before_return_checked)),
        ('RULE_2_BACKTEST_BEFORE_DEPLOY', bool(backtest_before_deploy_passed)),
        ('RULE_3_OVERFITTING_AWARENESS', bool(overfitting_deflated_sharpe_checked)),
        ('RULE_4_DATA_INTEGRITY_FIRST', bool(data_integrity_verified)),
        ('RULE_5_EXECUTION_REALISM', bool(execution_costs_modeled)),
    )
    failed = tuple(name for name, ok in checks if not ok)
    if failed:
        return LifecycleHookVerdict(False, failed, 'PAPER_ONLY', f'LIFECYCLE_HOOK_VIOLATION({failed})')
    return LifecycleHookVerdict(True, (), 'PAPER_ONLY', 'ALL_5_IMMUTABLE_RULES_VERIFIED')
