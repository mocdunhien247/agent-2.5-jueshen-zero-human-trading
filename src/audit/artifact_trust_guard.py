from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class ArtifactTrustVerdict:
    trusted: bool
    computed_sha256: str
    reason: str

def verify_trusted_artifact(
    artifact_path: str,
    expected_sha256: str,
    allowed_base_dir: str = ".",
    explicit_trust_opt_in: bool = False,
) -> ArtifactTrustVerdict:
    """
    Microsoft-Qlib-inspired Zero-Trust Artifact Loader Guard:
    - Defaults to untrusted (fail-closed) unless explicit_trust_opt_in=True is passed.
    - Blocks path traversal outside allowed_base_dir and verifies exact SHA-256 integrity.
    """
    if not explicit_trust_opt_in:
        return ArtifactTrustVerdict(False, "", "UNTRUSTED_ARTIFACT_DEFAULT_FAIL_CLOSED")

    exp = (expected_sha256 or "").strip().lower()
    if len(exp) != 64:
        return ArtifactTrustVerdict(False, "", "INVALID_EXPECTED_SHA256_FORMAT")

    base = Path(allowed_base_dir).resolve()
    target = Path(artifact_path).resolve()
    if base != target and base not in target.parents:
        return ArtifactTrustVerdict(False, "", "ARTIFACT_PATH_TRAVERSAL_BLOCKED")

    if not target.is_file():
        return ArtifactTrustVerdict(False, "", "ARTIFACT_FILE_NOT_FOUND")

    digest = hashlib.sha256(target.read_bytes()).hexdigest().lower()
    if digest != exp:
        return ArtifactTrustVerdict(False, digest, "ARTIFACT_SHA256_MISMATCH_TAMPERED")

    return ArtifactTrustVerdict(True, digest, "ARTIFACT_CRYPTOGRAPHICALLY_TRUSTED")
