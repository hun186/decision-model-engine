# DME demonstration quickstart
Run in the repository root after the model backend is installed and its identity verified. See docs/h100-runbook.md after PR #5 is merged.
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
python -m pytest -q
export DME_BACKEND=kev
read -rs -p 'DME API Key: ' DME_API_KEY; echo
export DME_API_KEY
python -m uvicorn dme.api:app --host 127.0.0.1 --port 9012
```
Open http://127.0.0.1:9012/demo on the same workstation. For an authorized remote operator, use an approved private SSH tunnel rather than opening the service to the LAN before TLS and access policy are ready. The API documentation is /docs.
Load bundled synthetic input or upload demo/scale_input.json. Enter key and run. The GUI does not manufacture scores; if backend is unavailable the request fails. /health indicates process availability only.
For scale benchmarks use --data demo/scale_input.json --gold demo/scale_gold.json. Set batch list 1,5,10,20,50,100 for Kev; 1,5,10,20,50,64 for Clef. The current benchmark saves cases independently and returns nonzero if any planned case fails or is unsupported. Start with smaller demo/input.json and demo/gold.json.
No actual GPU throughput or production quality has been established. Synthetic gold is a demonstration expectation, not a validated operational label set. API results are scores, not calibrated probabilities. GUI displays full original documents, not evidence spans.
