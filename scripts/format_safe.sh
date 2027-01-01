#!/usr/bin/env bash
set -euo pipefail
ruff check src/ tests/ app.py --fix
ruff format src/ tests/ app.py
echo "📋 Thay đổi sau khi format (hãy review trước khi git add):"
git status -sb
