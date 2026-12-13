# Technical Decisions

> 類型：Durable rationale。只記錄存在實質取捨、會約束後續維護的決策；一般程式修改放 `memory.md` 即可。

## Active Decision Index

| ID | 決策 | 狀態 | 日期 | 影響範圍 | 被取代／取代者 |
| --- | --- | --- | --- | --- | --- |
| `ADR-0001` | DME 獨立於 `text-category-profiler`、GLM 與 SRAF，採 API-first、local-first，P0 後端為 Kev-9B 與 Clef-Flash 9B（BF16、零樣本） | Accepted | 2026-12-08 | `dme/`, 專案邊界 | — |
| `ADR-0002` | 授權每輪最多 10 PR 自主開發與驗證後合併，嚴格執行精確 PR HEAD 之 Hosted CI + 官方 Codex Code Review + `expected HEAD SHA` 合併閘門（取代 `specs/mvp.md` 初期不自動合併聲明） | Accepted | 2026-12-08 | PR／Review／Merge 流程 | 取代 `specs/mvp.md` 初期 no-auto-merge 敘述（僅限已驗證 repo 變更） |
| `ADR-0003` | 禁止未另行授權的正式部署、正式敏感資料存取、外部教師模型傳輸或模型訓練；絕不以 CPU mock／合成 test double 冒充真實模型推論 | Accepted | 2026-12-08 | 安全、資料、測試與展示 | — |
| `ADR-0004` | 初期暫行 `.ai/` 目錄，待移轉官方 `ai-project-md-template` 與歷史設計原件 | Superseded（框架部分） | 2026-12-08 | `.ai/` | 框架部分由 `ADR-0005` 取代；歷史原件移轉仍待處理（`KI-004`） |
| `ADR-0005` | 正式導入官方 AARM 通用框架（`hun186/ai-project-md-template` v1.0.0 @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`），100% 保全專案專屬規則、既有決策、待辦與歷史記憶 | Accepted | 2026-12-13 | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.ai/` | 取代 `ADR-0004` 之暫行 `.ai/` 框架聲明 |
| `ADR-0006` | 常規知識更新與 Checkpoint 優先併入既有功能 PR（仍保留里程碑／中斷／壓縮前必要保存）；以 `NORMAL` 模式啟用本地 Framework Log（僅記錄、`.git/info/exclude` 排除、不提交／不上傳／不含刪除授權）；暫不初始化 `.ai/resource-profile.md` | Accepted | 2026-12-13 | `.ai/` 知識維護、本地觀測紀錄 | 補充 `ADR-0005`（不改動 AARM 核心與 `ADR-0002` 閘門） |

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

## 維護規則

- 狀態使用 `Proposed`、`Accepted`、`Superseded`、`Rejected` 或 `Deprecated`。
- 只有 `Accepted` 決策可視為目前設計約束；仍需與實際程式碼交叉查證。
- 新增決策請使用 `.ai/templates/decision-entry.template.md` 格式，使用遞增且不重用的 `ADR-XXXX` ID。
- 不記錄秘密、內部帳密或可識別個人的審批資訊。
