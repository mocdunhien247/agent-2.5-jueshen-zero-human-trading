# Operations Runbook
- Baseline: git status -sb && PYTHONPATH=. pytest -q
- UI: PYTHONPATH=. streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false
- Incidents: 502/401 check Codespaces port forwarding & process; S2/S3 keep CLOSE/CANCEL/STOP_LOSS and reconcile before reopening.
