import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".venv", "build", "dist"}
errors: list[str] = []
warnings: list[str] = []

def iter_files(roots: tuple[str, ...], suffixes: tuple[str, ...]):
    for root in roots:
        base = Path(root)
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            if p.is_file() and p.suffix in suffixes:
                yield p

for p in iter_files(("src",), (".py",)):
    text = p.read_text(encoding="utf-8", errors="ignore")
    if "components.v1" in text or "components.html(" in text:
        errors.append(f"[DEPRECATED UI] {p}: vẫn còn dùng components.html (cần đổi sang st.iframe).")

corpus = "\n".join(
    p.read_text(encoding="utf-8", errors="ignore")
    for p in iter_files(("src", "config"), (".py", ".json", ".yaml", ".yml", ".toml"))
)
invariant_patterns = {
    "PAPER_ONLY": r"paper[_\-]?only",
    "fail_closed": r"fail[_\-]?closed",
    "live_execution": r"live[_\-]?execution",
    "affects_execution": r"affects[_\-]?execution",
}
for label, pat in invariant_patterns.items():
    if not re.search(pat, corpus, flags=re.IGNORECASE):
        warnings.append(f"[INVARIANT CHECK] Không thấy '{label}' trong src/ hoặc config/.")

for w in warnings:
    print(f"⚠️  {w}")

if errors:
    print("❌ JUESHEN GUARD CHẶN COMMIT:")
    for err in errors:
        print(f"  - {err}")
    sys.exit(1)

print("✅ Jueshen Guard: Đạt kiểm tra quy tắc tĩnh.")
