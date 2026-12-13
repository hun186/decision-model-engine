# AARM v1.0.0 實戰運行非敏感觀測基準與中央回饋摘要

> 類型：Non-sensitive observation baseline & central feedback summary（依據 `.ai/FRAMEWORK_LOG.md` 持久化精簡非敏感結論之原則保存；不含原始 Log、完整提詞、秘密、私人本機路徑或未實測推估數據）。

## 1. 觀測範圍與覆蓋說明

- **目標專案**：`hun186/decision-model-engine`（branch `main`）
- **改良前查證基準 HEAD**：`1e8564dd4dea0692f8d85fb64689186552504495`（PR #91 合併後，且已獲授權刪除剩餘 3 個歷史遠端分支）
- **有效框架來源**：`hun186/ai-project-md-template` @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`（tag `v1.0.0`）
- **觀測期間**：`2026-12-13T07:17:42Z`（PR #85 合併）至 `2026-12-13T09:21:37Z`（PR #91 合併），涵蓋本輪 8 個已合併 PR（PR #84–#91）
- **證據來源與覆蓋缺口**：
  - `tool_observed`：Git 檔案大小與行數、GitHub PR API 元資料、Hosted CI run 結果、官方 Codex Code Review 討論串狀態。
  - `agent_reported`：本會話內發生 1 次上下文壓縮（compaction）後依 `.ai/{status,handoff,memory,evidence}.md` 續接之過程。
  - **明確缺口**：PR #85–#91 期間本地 Framework Log 尚未核准啟用，因此無該期間之 `AARM-LOG-1` 原始 JSONL 事件；不回填假事件或偽造歷史時間戳。

## 2. 改良前非敏感觀測基準（Baseline Before Maintenance）

### 2.1 `.ai/` 與入口檔案體積基準（查證於 `1e8564dd`）

| 類別／檔案 | 改良前行數 | 改良前位元組 | 說明 |
| --- | ---: | ---: | --- |
| 根目錄 4 入口（`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`） | — | 2,421 B | 四平台原生入口齊備 |
| `.ai/` 全體（37 檔） | — | 245,475 B (239.7 KB) | 含協定、模板、active 知識與 archive |
| `.ai/CORE.md`（框架核心） | 54 | 22,408 B | 單檔最大之框架核心規範 |
| `.ai/backlog.md`（改良前） | 105 | 21,676 B | 歷史階段敘述堆積，逼近 24 KB 濃縮門檻 |
| `.ai/memory.md` | 89 | 11,267 B | 9 筆 Recent Outcomes（已將 PR #1–#78 移入 archive） |
| `.ai/archive/memory-2026-12-early.md` | 104 | 22,120 B | PR #1–#78 原樣歸檔 |
| `.ai/project.md` | 122 | 11,507 B | 改良前含過時 OPEN PR #84 敘述與漏列新端點 |
| `.ai/architecture.md` | 100 | 11,902 B | 改良前漏列 `simple_api.py`/`excel_api.py`/`h100_text_suite.py` |
| `.ai/contracts.md` | 101 | 10,326 B | 已於 PR #86/#90 同步更新 |
| `.ai/workflows.md` | 82 | 7,982 B | 改良前保留未安裝 pytest 之初期描述 |
| `.ai/known_issues.md` | 67 | 6,137 B | 改良前 Recently Resolved 仍寫「待授權提交／合併」 |
| `.ai/decisions.md` | 53 | 5,479 B | `ADR-0001`–`ADR-0005` |
| `.ai/evidence.md` | 15 | 5,871 B | 證據索引（含 exact SHA 與 CI run IDs） |
| `.ai/handoff.md` | 28 | 3,473 B | 交接摘要 |
| `.ai/status.md` | 10 | 1,528 B | 即時狀態 |

### 2.2 本輪 PR 類型、Checkpoint 數量與閘門統計（PR #84–#91，分母 = 8 PR）

| 指標 | 觀測數值 | 證據類型 | 備註 |
| --- | --- | --- | --- |
| 總合併 PR 數（對比上限 10 PR/輪） | 8 / 10 | `tool_observed` | PR #85, #86, #84, #87, #88, #89, #90, #91 |
| 框架導入 PR | 1（PR #85） | `tool_observed` | AARM v1.0.0 首次安裝與初始化 |
| 功能／修復 PR | 5（PR #86, #84, #88, #89, #90） | `tool_observed` | 皆含程式與對應測試（PR #86/#90 同步更新 `.ai/contracts.md`） |
| 獨立純文件 Checkpoint PR | 2（PR #87, #91；佔 25%） | `tool_observed` | 每次均觸發完整 Hosted CPU + Browser E2E + Codex Review |
| 精確 HEAD Hosted CI 通過率 | 8 / 8（100%） | `independently_verified` | 皆以精確合併前 HEAD SHA 通過 CPU + Browser E2E |
| 官方 Codex Review CLEAN 通過率 | 8 / 8（100%） | `independently_verified` | 合併時皆為 0 未解 review threads，且使用 `--match-head-commit` |
| 官方 Codex Review 實質缺陷攔截數 | **5 項 P2**（分布於 3 個功能 PR） | `independently_verified` | PR #86：1 項（6 消費者忽略 `auto`）；PR #84：1 項（Ctrl+C 中斷漏寫 checkpoint）；PR #89：3 項（阻塞 event loop、畸形 ZIP/XML 500、`IllegalCharacterError` 500） |
| 上下文壓縮（Compaction）續接結果 | 1 次壓縮後成功續接 PR #90 合併、分支稽核與 PR #91 checkpoint，零重工 | `agent_reported` + `tool_observed`（Git/PR 連續紀錄） | 依 `.ai/{status,handoff,memory,evidence}.md` 對齊精確 SHA |
| 遠端分支清理與授權遵守 | 79 個已合併分支於 PR #85 後清理；3 個未合併歷史分支經唯讀稽核並獲使用者明確核准後刪除 | `tool_observed` | 零未授權刪除；唯讀 Git 查詢使用 `--no-optional-locks` |

### 2.3 未實測項目（嚴禁推算為實績）

| 指標 | 數值 | 狀態說明 |
| --- | --- | --- |
| Token 總耗用／節省量 | `UNKNOWN` | 本環境無 API token 計量工具，不得依檔案大小推算為實績 |
| 人工／總開發工時節省 | `UNKNOWN` | 僅具 PR 合併時間戳，缺乏無 AARM 對照組，不得推論節省幅度 |
| 運算／API 財務成本 | `UNKNOWN` | 未取得帳單或計費遙測，不得估算為實績 |
| 真實 H100 模型推論品質／效能 | `UNKNOWN`（尚未執行） | 本輪驗證皆為 CPU mock 與 loopback Chromium E2E |

---

## 3. 可回饋 AARM 中央框架之問題摘要（依根因四分類）

> 用途：**供診斷與改善參考，非對中央框架 repo 的寫入或修正授權**。

### A. 框架規範缺口（Framework Spec Gaps）
1. **常駐現況文件（`project.md` / `architecture.md` / `known_issues.md`）缺少明確的更新觸發檢查點**：`CORE.md` 與 `DELIVERY.md` 強調更新 `status.md`、`handoff.md`、`memory.md`、`evidence.md`，但未明確規範「新增公開入口／合併重大功能 PR／結案既有 OPEN PR 時」同步檢核 `project.md`、`architecture.md`、`known_issues.md`，容易造成次要現況檔與實際程式漂移。
2. **純文件 Checkpoint PR 在嚴格 CI 專案中的開銷未有明確節流指引**：當採用專案規定所有 PR 皆須通過完整 CI（含 Browser E2E）與官方 Review 且設有每輪 PR 上限時，規範尚未區分「併入功能 PR 的常規知識同步」與「僅在里程碑／中斷／壓縮前開立的獨立 Checkpoint PR」，容易產生高比例（本例 25%）重複空轉 CI 的純文件 PR。
3. **`backlog.md` 缺少對等於 `memory.md` 的明確濃縮門檻與歸檔觸發條件**：`memory.md` 有明確的 10 筆 / 200 行 / 24 KB 濃縮規則，但既有專案併入大量歷史階段段落至 `backlog.md` 時（本例達 21.7 KB），缺乏清楚的「Active 表格 vs 歷史階段歸檔」上限提醒。

### B. 代理人執行偏差（Agent Execution Deviations）
1. **Codex 自動審查與手動 `@codex review` 重複觸發（PR #89）**：開立 PR 後 `chatgpt-codex-connector` 已會自動啟動審查，代理人於初期 PR 曾緊接著手動留言 `@codex review`，造成同一 SHA 產生兩組平行 review threads 增加處理摩擦（後續 PR #90/#91 已修正為僅在後續 push commit 時才觸發）。
2. **功能 PR 內只更新部分現況檔**：PR #86/#88/#89/#90 同步維護了 `contracts.md`，但漏了同步更新 `project.md`、`architecture.md` 與 `known_issues.md` 的已結案條目，需透過本次維護 PR 一次補齊。
3. **初步撰寫 `evidence.md` 時間戳時曾出現近似值（已在提交前自行攔截修正）**：PR #91 提交前重新以 `gh pr view --json mergedAt` 查證並更正為精確 UTC，提醒代理人不可憑記憶填寫時間戳。

### C. 專案文件維護問題（Project Doc Maintenance Issues）
1. **舊有暫行 `backlog.md` 的歷史寫作格式未於首次導入時分流**：為 100% 保全原有暫行 `.ai/backlog.md`，首次安裝（PR #85）將 PR #1–#84 的 75 行編年進度直接留在 active 檔內，直至本次維護才保全式移入 `.ai/archive/backlog-2026-12-early.md`。
2. **專案特定現況文字未隨里程碑退役**：`project.md` 仍留有「導入當下 OPEN PR #84 協調」字句、`known_issues.md` 留有「待授權提交／合併」暫態文字、`workflows.md` 留有「本環境缺 pytest」之舊容器描述。

### D. 平台限制（Platform Constraints）
1. **短生命週期／無狀態遠端容器與本地 Log 持久性衝突**：`.ai/FRAMEWORK_LOG.md` 要求本地 `.ai/logs/framework/` 不進 Git（避免敏感資料與 repo 膨脹），但在雲端沙箱或全新 checkout 環境下，跨工作階段／跨機器換環境時本地原始 JSONL 無法自動延續，只能依靠已授權之非敏感摘要與 `.ai/evidence.md` 接力。
2. **無法自動觀測真實 Token／成本指標**：遠端代理執行環境未向代理人暴露精確 token 用量與帳單資料，導致 `FRAMEWORK_LOG.md` 無法由代理人側產出實測 Token／成本效益比較。
3. **平台啟動時可能早於入口讀取觸發 Git 探查**（已於 `AGENTS.md` 既有規範記載）：Markdown 規範無法從系統層強制攔截平台自身的前置 Git 呼叫，僅能約束代理人自主呼叫一律攜帶 `--no-optional-locks`。

---

## 4. 可直接貼至中央框架對話之非敏感回報提詞

> **標示：供診斷，非寫入或修正授權**（遵循 `.ai/FRAMEWORK_LOG.md` § 非敏感中央問題回報提詞，不含私人路徑、原始 Log、秘密或未驗證推算）。

```text
[AARM v1.0.0 實戰運行診斷回饋 — 供診斷，非寫入或修正授權]

- 問題 ID：待分配（可拆為 3 項中央規範候選）
- 適用框架來源 commit / 版本：hun186/ai-project-md-template @ 7962d0b099e00fa29cb7b9a5f11273fed5d28c03（tag v1.0.0）
- 目標專案別名與期間：Project-DME（Python API + Browser E2E 專案），2026-12-13T07:17Z 至 2026-12-13T09:21Z（共 8 個合併 PR，含 1 次上下文壓縮續接）
- 觸發意圖／條件：首次導入 AARM v1.0.0 後連續執行多 PR 自主開發與嚴格合併閘門（每輪上限 10 PR、精確 HEAD Hosted CI + 官方 Codex Review），於結案後檢核 `.ai/` 運作與維護成本。
- 預期與實際：
  1. [規範缺口候選 1 — 現況檔同步] 預期功能 PR 併入後 `project.md` / `architecture.md` / `known_issues.md` 維持與程式碼一致；實際因規範聚焦於 `status/handoff/memory/evidence`，導致連續 5 個功能 PR 後上述 3 份現況檔出現過時條目（例如已合併 PR 仍標 OPEN、新端點未列入入口表）。
  2. [規範缺口候選 2 — Checkpoint PR 節奏] 預期在嚴格 CI（含 Browser E2E）與 PR 數量上限下減少重複 CI 空轉；實際 8 個 PR 中有 2 個（25%）為純文件 checkpoint PR。建議中央規範明確區分「併入功能 PR 的常規知識同步」與「里程碑／中斷／壓縮前的獨立 checkpoint」。
  3. [規範缺口候選 3 — backlog 濃縮門檻] 預期 `backlog.md` 維持精簡 active 清單；實際沿用舊專案編年紀錄後膨脹至 21.7 KB（接近 24 KB），建議比照 `memory.md` 提供明確的濃縮門檻與歸檔格式建議。
  4. [已觀測之正面證據] 嚴格閘門在 3 個功能 PR 合併前實質攔截 5 項 P2 缺陷；1 次上下文壓縮後透過 `.ai/` 無重工續接；`memory.md` 成功維持 9 筆 / 11.3 KB。
- 證據類型與限制：檔案體積、PR 分類與 5 項 P2 攔截為 tool_observed / independently_verified；上下文續接為 agent_reported + Git/PR 連續紀錄。Token、工時與成本無實測儀表，一律為 UNKNOWN（不推算）。該期間本地 Framework Log 尚未啟用，已於 2026-12-13T09:48Z 起依 FRAMEWORK_LOG.md 以 NORMAL 模式啟用本地紀錄供後續觀察。
- 根因候選區分：上述 1–3 項為中央規範缺口與專案維護流程交互影響；另觀測到代理人偏差（曾重複手動觸發 `@codex review`）與平台限制（無狀態容器不自動跨機保存 git-ignored 本地 Log、無內建 Token 實測介面）。
- 建議重驗條件：於中央若補充現況檔同步檢查點、Checkpoint 併入指引與 `backlog.md` 濃縮規則後，於下一輪多 PR 實戰配合已啟用之本地 NORMAL Framework Log 觀察「獨立文件 PR 比例」與「現況檔漂移件數」。
```
