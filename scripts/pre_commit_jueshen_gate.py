from __future__ import annotations

import subprocess
import sys

from src.safety_gate.pre_patch_risk_predictor import predict_staged_or_paths


def main() -> int:
    proc = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        capture_output=True,
        text=True,
        check=False,
    )
    staged = [line.strip() for line in proc.stdout.splitlines() if line.strip().endswith(".py")]
    if not staged:
        return 0

    blocked = False
    for rep in predict_staged_or_paths(staged):
        if not rep.safe_to_apply:
            blocked = True
            print(f"[BLOCK] {rep.target}:")
            for f in rep.findings:
                print(f"  - {f.severity} {f.code}@{f.line} ({f.symbol}): {f.message}")

    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
