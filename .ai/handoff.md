# Active handoff

- **Task ID**: DME-012 baseline work observation candidate (session: chat connector; branch `feat/job-workload-observation`; review pending)
- **Target repo**: `hun186/decision-model-engine`
- **Target branch / Verified `main` HEAD SHA**: `main` @ `f1f033e519aecc9c037aa7993bcb4263423e99d1` (PR #95 merged)
- **Framework source**: `hun186/ai-project-md-template` @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`（tag `v1.0.0`）
- **Updated UTC date**: 2026-12-13
- **Open PRs**: workload candidate to be submitted; exact PR/head in GitHub. No other open PRs at start.
- **Remote branch hygiene**: `delete_branch_on_merge: true` 已啟用；3 個經唯讀稽核且獲使用者核准之歷史分支（`feat/request-model-usage` `619ce2ad`、`feat/native-quality-dual-worker` `91bd4be3`、`data/d3-maritime-pilot40` `b6985cb3`）皆已刪除，遠端僅剩 `main`。
- **Local Framework Log status**: 已依使用者核准與 `.ai/FRAMEWORK_LOG.md` 於本機以 `NORMAL` 模式啟用 `.ai/logs/framework/`（僅記錄授權、不含刪除授權），透過 repo-local `.git/info/exclude` 排除，不提交 Git、不自動上傳、不建外部服務；暫不初始化 `.ai/resource-profile.md`。
- **Observation baseline & AARM feedback**: 見 `docs/aarm-v1-observation-baseline.md`（保存改良前非敏感觀測基準與 4 類中央回饋摘要；未實測 Token／時間／成本一律標 `UNKNOWN`）。
- **Completed work in this round**:
  1. **PR #85**（merged `a0ec4672`）：安裝並初始化 AARM v1.0.0，啟用自動刪分支並清理 79 個已合併歷史分支。
  2. **PR #86**（merged `0a000a67`）：新增 `/v1/screen` 與 `/v1/screen/jobs*` 對外極簡整合端點、`Requirement {id, text}` 簡寫、`document_mode="auto"` 全 6 消費者統一與大批次非同步上限。
  3. **PR #84**（merged `e0b6409e`）：調解衝突並修正 `dme/h100_text_suite.py` 全生命週期 Ctrl+C 中斷持久化 P2 缺陷。
  4. **PR #87 / PR #91**（merged `901c9a0f` / `1e8564dd`）：PR #84–#90 AARM durable checkpoints（PR #76–#78 移至 `.ai/archive/memory-2026-12-early.md`）。
  5. **PR #88**（merged `eed6e12b`）：升級 `/demo` Web UI 支援 `auto` 自動切窗、`/v1/screen/jobs` 模式與 `GET /demo/simple`。
  6. **PR #89**（merged `467edddb`）：完成 `DME-011` HTTP `.xlsx` 匯入／範本／匯出 API（`dme/excel_api.py`）與 `/demo` UI 整合。
  7. **PR #90**（merged `1c29515d`）：新增 `POST /v1/screen/one`、`GET /v1/screen/jobs`、`GET /v1/jobs`（538 CPU tests PASS）。
  8. **AARM Knowledge Maintenance PR (`docs/aarm-knowledge-maintenance`)**：保全式歸檔 `.ai/backlog.md` 歷史段落、同步現況文件、新增 `ADR-0006`、啟用本地 `NORMAL` Framework Log 並保存非敏感觀測基準與中央回饋摘要。
- **Next options**:
  - Check exact-head CPU and Browser CI and official review for workload candidate; new tests authored but not locally executed. PR #95 exact-head CPU and both Browser E2E PASS, official Codex Review CLEAN, merged using expected HEAD SHA. No local framework log access in connector session. See evidence.md for verified PR #92/#95.
  - 待授權 H100 主機就緒時執行 `python -m dme.h100_text_suite` 實機評測與 D3 Pilot40 後續高解析度雙審研究。
  - 依實際外部串接需求擴充 API（如持久佇列、認證／多租戶、歷史設計原件 `KI-004` 移轉）。
- **Authorization & operating boundary**:
  - 遵循 `ADR-0002`（每輪上限 10 PR；本輪含本維護 PR 共 9 PR，精確 HEAD Hosted CI + 官方 Codex Code Review + `expected HEAD SHA` 合併閘門）、`ADR-0003` 與 `ADR-0006`（後續常規知識更新與 Checkpoint 優先併入既有功能 PR；里程碑／中斷／壓縮前仍保留必要保存機制）。

> 接續前請依 `.ai/RESUME.md` 重新核對遠端 refs 與現行授權；交接紀錄不授予新權限。
