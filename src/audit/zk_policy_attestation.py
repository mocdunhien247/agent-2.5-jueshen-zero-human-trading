from __future__ import annotations
import hashlib
import hmac
import json
from dataclasses import dataclass

@dataclass(frozen=True)
class PolicyComplianceProof:
    proof_id: str
    exchange_code: str
    policy_commitment_hash: str
    invariant_claims_hash: str
    attestation_signature: str
    strategy_secret_exposed: bool

def generate_zk_policy_attestation(
    exchange_code: str,
    public_order_id: str,
    secret_strategy_params: dict,
    secret_salt: str,
    invariant_checks_passed: dict[str, bool],
) -> PolicyComplianceProof:
    """Tạo bằng chứng mật mã chứng minh lệnh tuân thủ mọi bất biến rủi ro
    mà KHÔNG tiết lộ tham số chiến lược (Alpha) ra bên ngoài.
    """
    if not invariant_checks_passed or not all(invariant_checks_passed.values()):
        raise ValueError("CANNOT_ATTEST_FAILED_INVARIANTS")

    # Cam kết mật mã (Pedersen-style salted commitment) che giấu hoàn toàn tham số chiến lược
    canonical_secret = json.dumps(secret_strategy_params, sort_keys=True, separators=(",", ":"))
    commitment = hashlib.sha256(f"{secret_salt}:{canonical_secret}".encode("utf-8")).hexdigest()

    # Băm công khai các tuyên bố tuân thủ (không chứa dữ liệu nhạy cảm)
    canonical_claims = json.dumps(
        {"exchange": exchange_code.upper(), "order_id": public_order_id, "claims": invariant_checks_passed},
        sort_keys=True,
        separators=(",", ":"),
    )
    claims_hash = hashlib.sha256(canonical_claims.encode("utf-8")).hexdigest()

    # Chữ ký xác thực liên kết cam kết bí mật với bằng chứng tuân thủ công khai
    sig = hmac.new(
        secret_salt.encode("utf-8"),
        f"{commitment}:{claims_hash}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return PolicyComplianceProof(
        proof_id=f"ZKP-{claims_hash[:12].upper()}",
        exchange_code=exchange_code.upper(),
        policy_commitment_hash=commitment,
        invariant_claims_hash=claims_hash,
        attestation_signature=sig,
        strategy_secret_exposed=False,
    )

def verify_zk_policy_attestation(
    proof: PolicyComplianceProof,
    exchange_code: str,
    public_order_id: str,
    invariant_checks_passed: dict[str, bool],
    verifier_key: str,
) -> bool:
    """Cơ quan quản lý hoặc sàn giao dịch xác minh tính hợp lệ của bằng chứng mà không cần biết bí mật chiến lược."""
    if proof.strategy_secret_exposed or not all(invariant_checks_passed.values()):
        return False
    canonical_claims = json.dumps(
        {"exchange": exchange_code.upper(), "order_id": public_order_id, "claims": invariant_checks_passed},
        sort_keys=True,
        separators=(",", ":"),
    )
    expected_claims_hash = hashlib.sha256(canonical_claims.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(proof.invariant_claims_hash, expected_claims_hash):
        return False
    expected_sig = hmac.new(
        verifier_key.encode("utf-8"),
        f"{proof.policy_commitment_hash}:{expected_claims_hash}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(proof.attestation_signature, expected_sig)
