# Active handoff

- **Task ID**: `DME-001`（AARM 通用框架首次安裝與初始化）
- **Target repo**: `hun186/decision-model-engine`
- **Target branch / Verified base SHA**: `main` @ `670b0fb1cbcb4c432bb8992cc2ef743d7b8e15c1`
- **Framework source**: `hun186/ai-project-md-template` @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`（tag `v1.0.0`，已合併至 `main`）
- **Updated UTC**: `2026-12-13T07:13:00Z`
- **Delivery branch**: `chore/install-aarm`（經使用者授權建立 PR，待精確 HEAD Hosted CI 與官方 Codex Code Review 通過後以 `--delete-branch` 併入 `main`）。
- **Related open PR on target repo (remote verified)**:
  - PR #84 (`feat/h100-text-sequential-suite` -> `main`, head `cccc491dd201daa18eeac4012fbfab0bc3ba3014`, title: `DME: sequential Kev/Clef text benchmark suite`) — 修改 `.ai/backlog.md`, `dme/h100_text_suite.py`, `docs/h100-text-sequential-suite.md`, `tests/test_h100_text_suite.py`。本 PR 併入 `main` 後，PR #84 合併前須協調 `.ai/backlog.md`。
- **Completed work**:
  - 自官方 `hun186/ai-project-md-template` v1.0.0（`7962d0b099e00fa29cb7b9a5f11273fed5d28c03`）補齊全部 37 份缺少的跨平台入口與 `.ai/` 模板檔案。
  - 依 `dme/` 原始碼、`pyproject.toml`、`README.md`、`specs/mvp.md` 與 `.github/workflows/` 初始化 `.ai/{project,status,workflows,architecture,contracts,known_issues,handoff,evidence}.md`。
  - 100% 保全既有暫行 `.ai/{decisions,backlog,memory}.md` 內容與專案專屬交付閘門；將 `memory.md` 早期 PR #1–#73 原樣歸檔至 `.ai/archive/memory-2026-12-early.md` 並建立索引。
  - `README.md` 判定 `ADEQUATE` 並原樣保留；未建立 `.ai/resource-profile.md` 或 `.ai/logs/framework/`；未修改任何產品程式碼、依賴或 `.gitignore`。
- **Next step**:
  1. 確認本 PR 精確 HEAD 之 Hosted CI（`CPU contract tests` + `Browser demonstration E2E`）與官方 Codex Code Review 全數通過後併入 `main` 並刪除分支。
  2. 視使用者優先序檢視並處置既有 OPEN PR #84、真實 H100 評測（`DME-006`/`DME-014`）、D3 Pilot40 後續高解析度雙審研究與歷史設計原件移轉（`KI-004`）。
- **Authorization boundary**:
  - 本輪僅獲授權於 `hun186/decision-model-engine` 完成 AARM 安裝 PR 交付（含驗證後併入 `main` 與刪分支），以及開啟 `delete_branch_on_merge` 與清理已合併歷史遠端分支；不含產品程式修改、依賴變更、資源設定初始化、Log 目錄建立、未合併分支刪除或正式部署。

> 接續前請依 `.ai/RESUME.md` 重新核對遠端 refs 與現行授權；交接紀錄不授予新權限。
