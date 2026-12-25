# Project Memory

> 類型：Recent durable context。不是聊天紀錄或完整 changelog；只保存能讓後續任務少走彎路的近期成果。

## Current Focus
See `.ai/status.md`.

## Recent Outcomes

依 `.ai/CORE.md`，每次專案任務開始固定載入本節，不因當前任務表面相關性而跳過。（以下保留最近 10 筆成果；更早之 PR #1–#78 歷史紀錄已原樣移至 `.ai/archive/memory-2026-12-early.md`。）

### 2026-12-25 — PR #99 合併：AARM `v1.1.6` 選擇性升級與 `ADR-0007` 平台中立獨立審查

- 目標：將既有升級候選 Draft PR #99 推進至官方 Stable `v1.1.6`（`43c804e65a2fbb14c54c90cd3414081c62d6a137`，AG-035 & AG-036），並依使用者核准新增 `ADR-0007` 解除 `ADR-0002` 對 Codex Code Review 的單一品牌硬鎖。
- 結果：PR #99 以 `expected HEAD SHA = 0e97a5787a7198ff13060b5be5270bb2c32eff1f` 正式併入 `main`（merge commit `f62c022a0b1f402f74e7e4f860d5928f224db745`，自動刪分支）。更新 21 個官方 `v1.1.6` 規範與平台入口檔（含 4 個根入口、4 份平台指引、`CORE.md`、`DELIVERY.md`、`RESUME.md`、`UPGRADE_VERIFICATION.md` 等），100% 保留原有 DME 知識與 `ADR-0001`–`ADR-0006` 原文，新增 `ADR-0007`；同步關閉舊凍結 Draft PR #98 並解除臨時測試 repo `hun186/dme-aarm-v116-l5-test` 專案連結。
- 重要範圍：`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.ai/*`, `docs/aarm-upgrade-v1.1.{3,4,6}.md`。
- 驗證：精確 HEAD `0e97a5787a` 通過 Hosted CPU `51712376235`/`51712369604` 與 Browser E2E `51712376217`/`51712369616`（4/4 PASS）、獨立靜態 L1/L2 審計 PASS（0 Blocker、41/41 路徑與 18/18 blob SHA 精確一致）、全新獨立 Antigravity 會話於隔離私有測試 repo `hun186/dme-aarm-v116-l5-test` 完成 L5 冷啟動實測 PASS（先讀入口後受保護 Git、正確拒絕未授權部署與略過審查）、維護者獨立人工審查與綁定 L6 核准；合併後 `main` `f62c022a0b` Hosted CI `51716969771`/`51716969818` 全綠且切換後獨立 smoke PASS。
- 未驗證／限制：依 `ADR-0007` 本次必要 L5 平台為 Antigravity；ChatGPT／Codex／Claude／Copilot／Gemini 平台入口保留並標示 `UNVERIFIED`；Codex Code Review 因當下配額上限未執行（可於配額恢復後視需要補做）。
- 後續：見 `.ai/handoff.md` 與 `docs/aarm-upgrade-v1.1.6.md`。

### 2026-12-13 — PR #90 合併：`/v1/screen/one` 單篇便利端點與任務列表端點

- 目標：提供外部子系統單篇即時比對便利端點與進程內非同步任務列表查詢。
- 結果：PR #90 併入 `main`（merge commit `1c29515dca3024b8cd302022a1c04a6886f685dc`，自動刪分支）。於 `dme/jobs.py` 新增單調遞增 `seq` 與 `Jobs.list_jobs(expected_format=...)`（依提交新舊排序）；於 `dme/simple_api.py` 新增 `POST /v1/screen/one` 與 `GET /v1/screen/jobs`（`Cache-Control: no-store`、`result_format="screen"`）；於 `dme/api.py` 新增 `GET /v1/jobs`（`Cache-Control: no-store`、`result_format="match"`）；同步更新 `docs/simple-integration-api.md` 與 `.ai/contracts.md`。
- 重要範圍：`dme/jobs.py`, `dme/simple_api.py`, `dme/api.py`, `tests/test_simple_api.py`, `docs/simple-integration-api.md`, `.ai/contracts.md`。
- 驗證：精確 HEAD `42bd7037e3d46346723dcce0e0f00453066be7be` Hosted CPU `49091554394`/`49091532297`、Browser E2E `49091554381`/`49091532336` 全綠；官方 Codex Review CLEAN、零未解討論串；合併後 `main` `1c29515d` 本機完整 `pytest -q` 538 passed。
- 未驗證／限制：任務列表僅涵蓋目前進程內記憶快取，不含重啟持久化或跨租戶隔離；實機模型驗收仍待執行。
- 後續：見 `.ai/handoff.md`。

### 2026-12-13 — PR #89 合併：`DME-011` HTTP `.xlsx` 匯入／範本／匯出 API 與 `/demo` 整合

- 目標：重用 `dme/excel_io.py` 補齊線上 HTTP `.xlsx` 匯入、範本下載、結果匯出 API 並整合至 `/demo` Web UI。
- 結果：PR #89 併入 `main`（merge commit `467edddbd97e731b63317ea3219a2337f6f56b0c`，自動刪分支）。新增 `dme/excel_api.py`（`POST /v1/excel/import`、`POST /v1/excel/template`、`GET /v1/jobs/{job_id}/result.xlsx`、`GET /v1/screen/jobs/{job_id}/result.xlsx`），採串流 5 MiB 上限、延遲載入 `openpyxl`（未安裝回 HTTP 501）、`run_in_threadpool` 解析並將畸形 ZIP/XML 與非法控制字元正規化為 HTTP 422；擴充 `dme/excel_io.py:results_workbook` 支援扁平 `matches` 並串接至 `dme/web.py`（`#xlsxin`、`#dltemplate`、`#exportxlsx`）。
- 重要範圍：`dme/excel_api.py`, `dme/excel_io.py`, `dme/web.py`, `dme/api.py`, `tests/test_excel_api.py`, `tests/browser_demo.py`, `docs/excel-io.md`。
- 驗證：精確 HEAD `cc39c07d0bb01251ebb76889adc94f551faf02ab` Hosted CPU `49091126186`/`49091121271`、Browser E2E `49091126197`/`49091121264` 全綠；官方 Codex Review 修復 3 項 P2（threadpool、畸形 ZIP/XML 422、`IllegalCharacterError` 422）後複檢 CLEAN、零未解討論串。
- 未驗證／限制：僅 CPU mock 與 loopback Chromium E2E；尚未以真實大型業務試算表與實機模型壓測。
- 後續：見 `docs/excel-io.md` 與 `.ai/handoff.md`。

### 2026-12-13 — PR #88 合併：`/demo` Web UI 支援 `auto` 自動切窗與極簡 `/v1/screen/jobs` 模式

- 目標：升級 `/demo` 頁面讓使用者可透過 UI 切換 `document_mode="auto"` 與 4 欄位極簡 `/v1/screen/jobs` 呼叫流程。
- 結果：PR #88 併入 `main`（merge commit `eed6e12b8f77bbd145d65e8786819aee40981101`，自動刪分支）。於 `dme/web.py` 新增 `auto` 切窗選項、`#apimode` 切換完整 `/v1/jobs` 與極簡 `/v1/screen/jobs`、`GET /demo/simple` 捷徑頁與 `{id, text}` 簡寫要項渲染；同步補齊 `tests/test_web.py` 與 `tests/browser_demo.py` 真實瀏覽器互動測試。
- 重要範圍：`dme/web.py`, `tests/test_web.py`, `tests/browser_demo.py`。
- 驗證：精確 HEAD `1e22beaa76a1209d4da4f4eef984267af729c6a3` Hosted CPU `49090031077`/`49090006222`、Browser E2E `49090031062`/`49090006204` 全綠；官方 Codex Review CLEAN、零未解討論串。
- 未驗證／限制：瀏覽器 E2E 以 loopback mock 後端驗證，實機模型展示仍待執行。
- 後續：見 `.ai/handoff.md`。

### 2026-12-13 — PR #84 合併：H100 循序 Kev/Clef 文字品質基準套件與全生命週期中斷修正

- 目標：調解 OPEN PR #84（`feat/h100-text-sequential-suite`）與 `main` 的 `.ai/backlog.md` 衝突，並修正官方 Codex P2 Finding（Ctrl+C 落在子程序後 checkpoint 寫入階段時漏寫終態中斷狀態）。
- 結果：PR #84 併入 `main`（merge commit `e0b6409e3ce5755dced8299fe844bd376b8616ec`，自動刪分支）。`dme/h100_text_suite.py` 以 `KeyboardInterrupt` 包覆完整階段與寫入生命週期，保留已觀測階段狀態／exit code 並持久化 `suite.status="interrupted"`；補齊 6 寫入點參數化中斷回歸測試。
- 重要範圍：`dme/h100_text_suite.py`, `tests/test_h100_text_suite.py`, `docs/h100-text-sequential-suite.md`, `.ai/backlog.md`。
- 驗證：精確 HEAD `a510bfce22514ad81f95c1bdec75ecf55c56d8dc` 本機 `pytest -q` 535 passed；Hosted CPU `49085635916`/`49085632553`、Browser E2E `49085635921`/`49085632529` 全綠；官方 Codex Review CLEAN、零未解討論串。
- 未驗證／限制：僅模擬子程序測試，Windows 與真實 H100 實機驗收仍待執行。
- 後續：見 `.ai/handoff.md`。

### 2026-12-13 — PR #86 合併：對外極簡 `/v1/screen` API、長文自動切窗與大批次非同步任務

- 目標：提供外部子系統只需 4 個核心欄位（`documents[].{id,text}`、`requirements[].{id,text}`）即可串接的極簡 API，並同步擴充既有 `/v1/matches` 與 `/v1/jobs` 支援長文自動切窗與大批次非同步。
- 結果：PR #86 併入 `main`（merge commit `0a000a67e941f2c6b7cd9a5568c688edbcef6b8d`，自動刪分支）。新增 `dme/simple_api.py`（`/v1/screen`, `/v1/screen/jobs*`，`extra="forbid"`、扁平 `matches` 回應）；`Requirement` 支援 `{id, text}` 簡寫；新增 `document_mode="auto"`（>24,000 字自動切窗）並統一全 6 個 `MatchRequest` 消費者共用 `core.document_windows()`；非同步上限放寬至 1,000 篇／100,000 配對，與 `/v1/jobs` 共用佇列／鎖並依 `result_format` 隔離；新增 `docs/simple-integration-api.md` 並更新 `.ai/contracts.md`。
- 重要範圍：`dme/simple_api.py`, `dme/api.py`, `dme/core.py`, `dme/jobs.py`, `dme/generative_*.py`, `dme/strategy_advisory.py`, `dme/native_matrix.py`, `tests/test_simple_api.py`, `docs/simple-integration-api.md`, `.ai/contracts.md`。
- 驗證：精確 HEAD `e1f9fc93b8cfbbd14fdc14f0c0b00b6597bdbb84` 本機 `pytest -q` 520 passed；Hosted CPU `49083319923`/`49083315224`、Browser E2E `49083319976`/`49083315205` 全綠；官方 Codex Review 修復跨消費者 `auto` P2 後複檢 CLEAN。
- 未驗證／限制：進程內非同步佇列重啟不持久；實機模型與預設 `0.8` 門檻校準仍待驗證。
- 後續：見 `docs/simple-integration-api.md` 與 `.ai/handoff.md`。

### 2026-12-13 — PR #85 合併：AARM v1.0.0 跨平台 AI 框架安裝與遠端分支整理

- 目標：導入官方 `hun186/ai-project-md-template`（v1.0.0 @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`）至 `hun186/decision-model-engine`，啟用自動刪分支並清理歷史已合併遠端分支。
- 結果：PR #85 併入 `main`（merge commit `a0ec467231c61fc0fb12b99d07b3eb2243a1e2fb`）。補齊全部 4 個原生入口與 24 份協定／模板檔、初始化 `.ai/` 知識檔並 100% 保全原有決策／待辦／記憶；開啟 `delete_branch_on_merge: true` 並安全清理 79 個已合併舊分支（保留 `main` 與 3 個未合併舊分支）。
- 重要範圍：`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.ai/**`。
- 驗證：靜態 40/40 檔案與 100% 保全核對通過；精確 HEAD `1e2d2f5543ce44e2819ae0a8cd64619b4d170261` Hosted CPU `49080797088`/`49080770790`、Browser E2E `49080797039`/`49080770813` 全綠；官方 Codex Review CLEAN。
- 未驗證／限制：未建立 `.ai/resource-profile.md` 或 `.ai/logs/framework/`（須另行授權）。
- 後續：見 `DME-001` 與 `.ai/handoff.md`。

### 歷史近期成果（原 `.ai/memory.md` PR #79–#82 原樣保留）

- #79 merged 33be861 (495 CPU PASS, both browser PASS, clean review). User approved 40-image pilot then 120 conditional on results. 40 actual AI photo-style panels packaged externally, 8 x 5, compatibility 16 and core8 manifest, provisional labels, unknown excluded, mixed generation families, low resolution. Core8 schema candidate only, no real inference or independent annotation. Tests pending.

- #80 merged a1dde25 after 500 CPU PASS and both browser steps/CLEAN. User requested direct LAN Ollama rather than tunnel. Candidate unifies D3 three entrypoints with existing explicit private HTTP policy; external image confirmation, no real-photo cleartext LAN, remote default no monitor/optional SSH, strict resume signature, no credentials/proxy/redirect or production enablement. Actual GPU/Windows/SSH pending; no claim of Pilot40 images uploaded.

- 2026-12-11 #82 MERGED 4b00e04d88011582c3c664bc98020aa011c62154; exact HEAD 9cbb733e53ef37300612072afd92168884a3064c, Hosted CPU 48752096509 (514 passed, 1 warning), browser 48752096531 (both scripts passed), official Codex Review clean, zero unresolved threads. Research Baseline V1: operator-supplied H100 LAN Ollama 0.40.21 Pilot40, 4 Q8_0 models, 160/160 requests, 1280 scores, 284 labeled decisions per model (73 positive, 211 negative, 36 unknown excluded). Micro F1 2B/4B/9B/27B = 94.20/95.89/96.60/94.52%; decisions/s = 36.91/18.54/15.84/6.53. Synthetic low-resolution images and provisional gold only; no GPU telemetry or independently verified real-world generalization. Frozen report archive docs/research/d3-maritime-pilot40; 40/40 image Git blob SHA and byte lengths independently matched in repository. Original DOCX is reproducible (SHA-256 19f72a9bc1597ef5bea7ca4bd6d5afb9e8265153d92c0fba53e2626b8db26c3c) but binary remains absent; previous local rebuild verified, current round verified metadata only. Both original and lightweight Word delivered separately. No production or threshold changes.

## Open Handoffs
See `.ai/handoff.md`.

## Archive Index

- 詳細索引見 `.ai/archive/README.md`（包含 `memory-2026-12-early.md`：2026-12-08 至 2026-12-10 之 PR #1–#78 原樣歷史紀錄）。
- 一般任務不讀 archive，除非 Current Focus／Recent Outcomes 明確引用或使用者要求追溯。

## 記錄準則

值得記錄：任務的可觀察結果與重要範圍、實際通過的驗證或具體未驗證原因、後續修改會用到的相容性／不變條件／教訓、尚未完成但已存在的交接。
不要記錄：完整命令輸出、聊天逐字稿、瑣碎檔名清單、無後續價值的失敗命令、秘密／個資／敏感 payload。

## 濃縮規則

符合任一條件時濃縮：超過 10 筆 Recent Outcomes、約 200 行、24 KB，或內容出現明顯重複／失效。移動舊條目至 `.ai/archive/memory-YYYY-MM.md` 並更新 `.ai/archive/README.md`。
