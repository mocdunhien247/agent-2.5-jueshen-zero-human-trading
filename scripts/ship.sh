#!/usr/bin/env bash
set -euo pipefail

MSG="${1:-chore(p46): update workspace}"

python3 -m py_compile app.py ui_workspace.py market_board.py tests/*.py
set -o pipefail; PYTHONPATH=. python3 -m unittest discover -s tests -q 2>&1 | grep -vE "ScriptRunContext|Session state does not function|streamlit run python3 -m unittest|Warning: to view this Streamlit app"
git add -A
if ! git diff --cached --quiet; then
  git commit -m "$MSG"
  git push origin main
fi

pkill -9 -f "streamlit run app.py" 2>/dev/null || true
sleep 1

JUSHEN_LIVE_FEED=1 nohup streamlit run app.py \
  --server.headless true \
  --server.address 0.0.0.0 \
  --server.port 8501 \
  --server.enableCORS false \
  --server.enableXsrfProtection false \
  --browser.gatherUsageStats false \
  > /tmp/jueshen_8501.log 2>&1 &

sleep 2
curl -sf -o /dev/null -w "8501 -> %{http_code}\n" http://127.0.0.1:8501/_stcore/health