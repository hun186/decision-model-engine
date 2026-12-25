# Technical Decisions

> 類型：Durable rationale。只記錄存在實質取捨、會約束後續維護的決策；一般程式修改放 `memory.md` 即可。

## Active Decision Index

| ID | 決策 | 狀態 | 日期 | 影響範圍 | 被取代／取代者 |
| --- | --- | --- | --- | --- | --- |
| `ADR-0001` | DME 獨立於 `text-category-profiler`、GLM 與 SRAF，採 API-first、local-first，P0 後端為 Kev-9B 與 Clef-Flash 9B（BF16、零樣本） | Accepted | 2026-12-08 | `dme/`, 專案邊界 | — |
| `ADR-0002` | 授權每輪最多 10 PR 自主開發與驗證後合併，嚴格執行精確 PR HEAD 之 Hosted CI + 官方 Codex Code Review + `expected HEAD SHA` 合併閘門（取代 `specs/mvp.md` 初期不自動合併聲明） | Accepted（部分由 `ADR-0007` 修訂） | 2026-12-08 | PR／Review／Merge 流程 | 取代 `specs/mvp.md` 初期 no-auto-merge 敘述；Codex 單一外部審查品牌鎖定條款由 `ADR-0007` 取代（其餘閘門保留） |
| `ADR-0003` | 禁止未另行授權的正式部署、正式敏感資料存取、外部教師模型傳輸或模型訓練；絕不以 CPU mock／合成 test double 冒充真實模型推論 | Accepted | 2026-12-08 | 安全、資料、測試與展示 | — |
| `ADR-0004` | 初期暫行 `.ai/` 目錄，待移轉官方 `ai-project-md-template` 與歷史設計原件 | Superseded（框架部分） | 2026-12-08 | `.ai/` | 框架部分由 `ADR-0005` 取代；歷史原件移轉仍待處理（`KI-004`） |
| `ADR-0005` | 正式導入官方 AARM 通用框架（`hun186/ai-project-md-template` v1.0.0 @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`），100% 保全專案專屬規則、既有決策、待辦與歷史記憶 | Accepted | 2026-12-13 | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.ai/` | 取代 `ADR-0004` 之暫行 `.ai/` 框架聲明 |
| `ADR-0006` | 常規知識更新與 Checkpoint 優先併入既有功能 PR（仍保留里程碑／中斷／壓縮前必要保存）；以 `NORMAL` 模式啟用本地 Framework Log（僅記錄、`.git/info/exclude` 排除、不提交／不上傳／不含刪除授權）；暫不初始化 `.ai/resource-profile.md` | Accepted | 2026-12-13 | `.ai/` 知識維護、本地觀測紀錄 | 補充 `ADR-0005`（不改動 AARM 核心與 `ADR-0002` 閘門） |
| `ADR-0007` | 採平台中立獨立審查與「純 Antigravity＋人工審查」路線：官方 Codex Code Review 改為可用時優先（可事後補做）而非單一品牌硬鎖；高風險（Tier 3）PR 得以獨立人工審查滿足外部審查閘門，AARM `v1.1.6` 升級必要平台範圍核定為 Antigravity（其餘平台入口保留並標示 `UNVERIFIED`） | Accepted | 2026-12-25 | PR／Review／Merge 流程、AARM 升級驗收範圍 | 部分取代 `ADR-0002` 之 Codex 單一品牌審查硬鎖（保留 10 PR 上限、精確 HEAD Hosted CI、zero unresolved findings、`expected HEAD SHA` 與 `ADR-0003` 安全邊界） |

## Decision Records

### Original 2026-12-08 Decisions (Preserved Verbatim)

## 2026-12-08 — first delivery and autonomous development
- DME is independent of text-category-profiler, GLM and SRAF; API-first and local-first.
- P0 backends Kev-9B and Clef-Flash 9B, BF16, zero-shot. Neither model has passed real Chinese/H100 evaluation.
- The user's instruction authorizes autonomous development and verified PR merges, up to 10 PRs per round. This supersedes the initial no-auto-merge statement in specs/mvp.md for verified repository changes only.
- Gate: identify exact current PR HEAD; Hosted CI success and required tests; official Codex Code Review completed for that SHA, no unresolved findings/review threads; mergeable, no conflicting changes; merge using expected HEAD SHA. No bypass, no fabricated test results. Record evidence and residual limitations. If not verified leave OPEN.
- No production deployment, live sensitive data access, external teacher-model transmission or training unless separately authorized; no GPU experiment is implied by CPU mock tests. Escalate consequential scope, security, data or licensing decisions; ordinary implementation choices need no repeated confirmation.
- Fast demonstrable deliverables: actual API-backed interface; never present synthetic labels or test doubles as genuine model output. Avoid manual corpus collection; automatic dataset factory is conditional after baseline.
- Historical design artifacts and ai-project-md-template migration remain pending; this .ai directory is provisional.

### ADR-0005 — 正式導入 AARM 跨平台 AI 代理人框架（v1.0.0）

- 狀態：`Accepted`（經 `chore/install-aarm` PR 交付並併入 `main`）
- 日期：`2026-12-13`
- 影響範圍：根目錄平台入口（`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`）與 `.ai/`
- 決策者／來源：使用者直接指令「安裝AI框架AARM，github.com/hun186/ai-project-md-template」
- 取代：`ADR-0004`（僅框架暫行部分；歷史設計原件移轉維持待辦）
- 被取代：`none`

#### Context
專案先前僅有暫行 `.ai/{decisions,backlog,memory}.md`，缺少統一的跨平台代理人入口、共用核心規範、交接／證據索引與記憶濃縮結構，且 `.ai/decisions.md` 與 `DME-001` 原即規劃後續導入 `hun186/ai-project-md-template`。

#### Decision
依官方已合併且釋出之 `hun186/ai-project-md-template` v1.0.0（commit `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`）執行 `.ai/BOOTSTRAP.md` 首次安裝與初始化：補齊全部缺少的平台入口與 `.ai/` 規範檔，初始化專案事實文件，並 100% 原樣保全原暫行 `.ai/{decisions,backlog,memory}.md` 與專案專屬交付閘門（每輪 10 PR 上限、精確 HEAD Hosted CI + 官方 Codex Code Review + `expected HEAD SHA` 合併）。

#### Consequences
- 正面：跨平台（Codex / Claude / Gemini / Copilot / Web）共用一致入口與知識結構；記憶與證據分流並將早期 checkpoint 歸檔避免常駐上下文膨脹。
- 代價／風險：導入 PR 須與遠端 OPEN PR #84 協調 `.ai/backlog.md`；未經另行授權不啟用 `.ai/resource-profile.md` 或 `.ai/logs/framework/`。
- 後續義務：專案專屬之較嚴格 Review／Merge Gate（`ADR-0002`）持續優先於一般 Tier 2 降級備援。

### ADR-0006 — AARM v1.0.0 運行後知識維護節奏與本地 NORMAL Framework Log 啟用

- 狀態：`Accepted`（經使用者 2026-12-13 明確核准）
- 日期：`2026-12-13`
- 影響範圍：`.ai/` 專案知識文件維護流程、本地 `.ai/logs/framework/`（不提交 Git）
- 決策者／來源：使用者於 AARM v1.0.0 實戰運行（PR #84–#91）後之明確核准指令
- 取代：`none`（補充 `ADR-0005`，維持 `ADR-0002`、`ADR-0003` 與 AARM 核心規範不變）
- 被取代：`none`

#### Context
AARM v1.0.0 導入後連續完成 8 個 PR（PR #84–#91），其中 2 個（PR #87、PR #91，佔 25%）為純文件 checkpoint PR，每次均需重跑完整 Hosted CI（含 Chromium E2E）與 Codex Review；同時 `.ai/backlog.md` 因累積歷史段落達 21.7 KB，部分常駐現況文件（`project.md`、`known_issues.md`）亦出現輕微滯後，且因尚未啟用本地 Framework Log，缺乏結構化事件觀測紀錄（詳見 `docs/aarm-v1-observation-baseline.md`）。

#### Decision
1. **知識更新併入功能 PR**：後續優先將必要的 `.ai/` 知識更新與 Checkpoint 納入既有功能 PR，避免無實質必要的獨立文件 PR；但重要里程碑、任務中斷與上下文壓縮前仍須保留必要持久化保存機制。
2. **啟用本地 `NORMAL` Framework Log**：依 `.ai/FRAMEWORK_LOG.md` 啟用本地 `.ai/logs/framework/`（`NORMAL` 模式，採輕量事件與既有 checkpoint 批次保存）。僅授權記錄，不包含自動刪除／清檔、提交原始 Log、自動上傳或建立外部服務；以 repo-local `.git/info/exclude` 排除 `/.ai/logs/framework/`（不盲改 `.gitignore`）。
3. **嚴守邊界**：暫不初始化 `.ai/resource-profile.md`；不修改 AARM 中央規範或 DME 內已安裝之框架核心檔案；不降低任何 CI、Codex Code Review、授權、安全或交付閘門。

#### Alternatives Considered
- **每次功能合併後皆開獨立 Checkpoint PR**：會消耗每輪 10 PR 上限並重複觸發瀏覽器 E2E CI。
- **啟用 `DEBUG` 模式或將 Log 提交 Git**：增加隱私／體積風險且違反 `.ai/FRAMEWORK_LOG.md` 預設不提交原則。

#### Consequences
- 正面：減少無實質必要之純文件 PR 開銷；降低 active `.ai/backlog.md` 體積；開始以結構化 `AARM-LOG-1` JSONL 累積本地可驗證觀測紀錄。
- 代價／風險：本地 Log 不進 Git，更換全新容器／checkout 時不會自動攜帶歷史原始 JSONL（需依賴非敏感摘要與 `.ai/evidence.md`）。
- 後續義務：每次功能 PR 提交前檢查受影響之現況檔（`project.md`／`contracts.md`／`backlog.md`／`status.md`／`handoff.md`）；批次寫入本地 Log 後確認 `git status` 不含 `.ai/logs/`。

#### Verification
- `git check-ignore -v .ai/logs/framework/index.json` 命中 `.git/info/exclude`。
- AARM 核心檔案與 4 個入口檔於本次維護 PR 之 `git diff` 零變更；`.ai/resource-profile.md` 不存在。
- 改良前基準與中央回饋摘要保存於 `docs/aarm-v1-observation-baseline.md`。

#### References
- `.ai/FRAMEWORK_LOG.md`, `.ai/archive/backlog-2026-12-early.md`, `docs/aarm-v1-observation-baseline.md`

### ADR-0007 — 平台中立獨立審查與純 Antigravity＋人工審查路線（鬆綁 Codex 單一品牌硬鎖）

- 狀態：`Accepted`（經使用者 2026-12-25 明確核准）
- 日期：`2026-12-25`
- 影響範圍：PR／Review／Merge 審查閘門、AARM `v1.1.6` 選擇性升級驗收範圍（`.ai/decisions.md`, `.ai/project.md`, `docs/aarm-upgrade-v1.1.6.md`）
- 決策者／來源：使用者明確指令「採這個『純 Antigravity＋人工審查』路線，codex review 如果之後有的話，可以補做，但不應該這樣直接鎖死。相關 decision.md 也做修正。」
- 取代：`ADR-0002` 中「強制綁定單一外部審查品牌（官方 Codex Code Review）」之鎖定條款（`ADR-0002` 原文保留供稽核追溯；其餘閘門包括每輪 10 PR 上限、精確 HEAD Hosted CI CPU + Browser E2E、零未解 finding／thread、`expected HEAD SHA` 合併與禁止繞過均完全保留）
- 被取代：`none`

#### Context
`ADR-0002` 最初將官方 Codex Code Review 設為所有 PR 合併前之唯一必備外部審查。實際推進 Draft PR #99（AARM `v1.1.6` 高風險選擇性升級）時，`chatgpt-codex-connector` 因配額上限無法審查（PR #99 comment `8033965921`），導致即使專案擁有者已準備以獨立人工審查搭配全新 Antigravity 冷啟動驗證，仍被單一外部服務配額完全鎖死。此鎖定亦與 AARM `v1.1.6`（`AG-035` 單一 AI 平台自主完備性及平台中立 Tier 1／Tier 3 獨立審查）精神衝突。

#### Decision
1. **解除單一品牌審查硬鎖，採平台中立獨立審查**：
   - 官方 Codex Code Review 改為 **Tier 1 可用時優先**；若配額不足或服務不可用，**不得鎖死開發與高風險交付**，並允許於後續配額恢復時視需要補做。
   - **高風險（Tier 3）PR**（含代理人框架更新、安全與交付閘門修改、破壞性資料或核心契約變更）：須取得**與實作者獨立的人工審查**（或合格外部獨立審查）＋精確 HEAD Hosted CI 全綠＋必要實機／等價性驗收＋綁定精確 HEAD 之專項核准；**不得**以同一開發上下文之自我審查或 Tier 2 子代理人備援取代。
   - **一般低風險 PR**：官方 Codex Code Review 可用時優先；不可用或配額耗盡時，可採獨立人工審查，或依 `.ai/DELIVERY.md` 採 Tier 2 備援（最新 HEAD 完整 Hosted CI＋獨立乾淨上下文對抗式子代理人審查），並誠實標註限制。
2. **AARM `v1.1.6` 升級必要平台範圍核定為 Antigravity**：
   - 本次 PR #99 正式採用之必要實機冷啟動（L5）平台核定為 **Antigravity**，須以真正獨立之全新 Antigravity 會話掛載精確候選 HEAD（透過可丟棄私有隔離測試 repo 預設分支或本機切分支）完成實測；**不得**以同一開發對話之子代理人或靜態檢查冒充 L5。
   - 其餘平台入口檔（`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.ai/platforms/*`）全部保留於 repo，未實測平台誠實標註 `UNVERIFIED`；日後若恢復或擴增其他平台（如 ChatGPT／Codex），再定向補驗必要能力即可，無需重裝框架。
3. **不弱化任何既有安全與交付核心閘門**：
   - 保留 `ADR-0002` 其餘條件（每輪最多 10 PR、精確 HEAD Hosted CPU + Browser E2E CI、零未解 finding／thread、無衝突、`expected HEAD SHA` 合併）、`ADR-0003`（禁未授權正式部署／敏感資料／外部教師模型／模型訓練／mock 冒充實機）與 `ADR-0006`（知識維護與本地 `NORMAL` Framework Log 邊界）。

#### Alternatives Considered
- **維持 `ADR-0002` Codex 單一硬鎖並持續無限期等待配額**：使單一外部服務配額成為所有高風險與日常維護之單點阻擋。
- **允許 Tier 2 子代理人直接核准 Tier 3 高風險 PR**：違反獨立信任邊界與 AARM 核心安全原則，明確拒絕。

#### Consequences
- 正面：消除單一 AI 審查服務配額造成之流程鎖死；讓專案可在「純 Antigravity＋獨立人工審查＋Hosted CI」下合規推進，同時保留日後隨時補做 Codex Review 的彈性。
- 代價／風險：高風險 PR 缺乏外部自動化 Bot 時，獨立人工審查須由維護者親自承擔審查責任；未實測之非 Antigravity 平台相容性維持 `UNVERIFIED` 直到另行補驗。
- 後續義務：每次使用獨立人工審查替代外部 Bot 時，須於 PR 明確記錄精確審查 HEAD、審查範圍與結論；不得將同對話子代理人自審混稱為人工或外部審查。

#### Verification
- `.ai/decisions.md` 保留 `ADR-0001` 至 `ADR-0006` 全文並記錄 `ADR-0002` -> `ADR-0007` 取代鏈。
- `.ai/project.md` 重要限制段落已同步引用 `ADR-0002`、`ADR-0007`（專案版本 metadata 維持 `v1.0.0` 直至正式合併採用）。
- PR #99 精確 HEAD 須通過 Hosted CI（CPU + Browser E2E）、獨立靜態 L1/L2 複審、全新隔離 Antigravity L5 冷啟動實測及獨立人工審查與 L6 專項核准。

#### References
- `.ai/DELIVERY.md`, `.ai/UPGRADE_VERIFICATION.md`, `docs/aarm-upgrade-v1.1.6.md`, PR #99 comment `8033965921`

## 維護規則

- 狀態使用 `Proposed`、`Accepted`、`Superseded`、`Rejected` 或 `Deprecated`。
- 只有 `Accepted` 決策可視為目前設計約束；仍需與實際程式碼交叉查證。
- 新增決策請使用 `.ai/templates/decision-entry.template.md` 格式，使用遞增且不重用的 `ADR-XXXX` ID。
- 不記錄秘密、內部帳密或可識別個人的審批資訊。
