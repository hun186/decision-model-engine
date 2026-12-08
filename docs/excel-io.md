# Excel local operator workflow (PoC)
Install `pip install -e '.[excel]'`. Generate an input workbook from the existing synthetic JSON:
```bash
python -m dme.excel_io template demo/input.json demo-input.xlsx
python -m dme.excel_io import demo-input.xlsx demo-request.json --batch 10
python -m dme.excel_io export actual-api-result.json demo-results.xlsx
```
Exactly three sheets: Documents (id,text), Requirements (id,title,background,scope), Aspects (requirement_id,id,focus,units). IDs are literal text; units is a JSON array of strings. No merged cells, formulas, inferred field mappings, or external data sources. Input validates the core request; no automatic submission. Export produces Decisions, CandidateEvidence (when available) and Metadata; input-derived text is literal, not Excel formulas. Excel cells have length limits: whole-document input remains limited by Excel, use JSON for longer texts. Local CLI only; no Web GUI Excel upload yet. No real model results included.
