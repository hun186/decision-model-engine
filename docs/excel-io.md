# Excel local operator workflow (PoC)
Install `pip install -e '.[excel]'`. Generate an input workbook from the existing synthetic JSON:
```bash
python -m dme.excel_io template demo/input.json demo-input.xlsx
python -m dme.excel_io import demo-input.xlsx demo-request.json --batch 10
python -m dme.excel_io export actual-api-result.json demo-results.xlsx
```
Exactly three sheets: Documents (id,text), Requirements (id,title,background,scope), Aspects (requirement_id,id,focus,units). IDs are literal text; units is a JSON array of strings. No merged cells, formulas, inferred field mappings, or external data sources. Input validates the core request; no automatic submission. Export produces Decisions, CandidateEvidence (when available) and Metadata; input-derived text is literal, not Excel formulas. Excel cells have length limits: whole-document input remains limited by Excel, use JSON for longer texts. No real model results included.

## HTTP API & `/demo` UI workflow
Requires `pip install -e '.[excel]'` (returns HTTP 501 without `openpyxl`) and `Authorization: Bearer $DME_API_KEY`:
- `POST /v1/excel/import` (raw `.xlsx` body, `<= 5 MiB`, optional query `question_batch`, `threshold`, `question_language`, `document_mode=whole|chunked|auto`): parses and validates workbook into `MatchRequest` JSON.
- `POST /v1/excel/template` (`MatchRequest` JSON): returns `.xlsx` template workbook (rejects raw requirements or cells `> 32,767` chars with HTTP 422).
- `GET /v1/jobs/{job_id}/result.xlsx` and `GET /v1/screen/jobs/{job_id}/result.xlsx`: exports completed job results as `.xlsx` (409 until completed; 404 on unknown or mismatched job format; 422 on Excel cell limit or illegal XML control characters).
- `GET /v1/jobs/{job_id}/result.csv` and `GET /v1/screen/jobs/{job_id}/result.csv`: zero-dependency UTF-8 BOM CSV export with spreadsheet formula-injection neutralization (works without `openpyxl` and when text contains control characters or cells `> 32,767` chars).
- `/demo` exposes `#xlsxin`, `#dltemplate`, `#exportcsv`, and `#exportxlsx` wired directly to these endpoints.
