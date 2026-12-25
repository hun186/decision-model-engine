# Active handoff

- **Task ID**: `DME-016`（`feat/dme-016-root-redirect-runtime-ui` — `GET /` → `/demo` redirect & on-demand `/v1/runtime` UI）
- **Target repo**: `hun186/decision-model-engine`
- **Target branch / Verified `main` HEAD SHA**: `main` @ `78b167891dbac4ca28200aecb91577dbbe51c75b`（PR #102 `DME-016` Conda launch scripts 已合併）
- **Framework source**: `hun186/ai-project-md-template`（原始導入 `v1.0.0` @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`；已選擇性更新至 Stable **`v1.1.6`** @ `43c804e65a2fbb14c54c90cd3414081c62d6a137`，必要實測平台：Antigravity，其餘平台保留入口檔並標示 `UNVERIFIED`）
- **Updated UTC**: `2026-12-25T10:52:00Z`
- **Open PRs**:
  - `feat/dme-016-root-redirect-runtime-ui`：`DME-016` 補齊 `GET /` → `/demo`（`307`）重導向與 `/demo` 手動 `/v1/runtime` 狀態檢視按鈕（`dme/web.py`, `tests/test_web.py`, `tests/browser_demo.py`）。
- **Remote branch hygiene**: `delete_branch_on_merge: true` 已啟用；PR #99、PR #100、PR #101、PR #102 合併分支已自動刪除。
- **Local Framework Log & Resource status**: 依 `ADR-0006` 不提交 `.ai/logs/framework/`，暫不初始化 `.ai/resource-profile.md`。
- **Recently completed work**:
  - **PR #102**（merged `78b167891d`，2026-12-25）：`DME-016` 操作員便利 Conda 啟動腳本（`scripts/launch_dme_conda.{sh,bat}` + 22 項測試；Hosted CI 4/4 PASS、Tier 2 獨立對抗式審查 CLEAN；Windows `.bat` 實機待驗證）。
  - **PR #100**（merged `0a528c007f`，2026-12-25）：`DME-012` 非同步任務剩餘時間估計（Hosted CI 4/4 PASS、Tier 2 獨立對抗式審查 CLEAN）。
  - **PR #101**（merged `eb786caf9c`，2026-12-25）：AARM `v1.1.6` 採用後 `.ai/` metadata 與證據索引同步。
- **Next options**:
  - 完成 `feat/dme-016-root-redirect-runtime-ui` PR 的 Hosted CI 與獨立審查，待核准後合併。
  - 待授權 H100 主機就緒時執行 `python -m dme.h100_text_suite` 實機評測與 D3 Pilot40 後續高解析度雙審研究。
  - 依實際外部串接需求擴充 API（如持久佇列、認證／多租戶、歷史設計原件 `KI-004` 移轉）。
- **Authorization & operating boundary**:
  - 遵循 `ADR-0002` + `ADR-0007`（每輪上限 10 PR、精確 HEAD Hosted CPU + Browser E2E CI、平台中立獨立審查——Codex Review 可用時優先且可事後補做、Tier 3 高風險須獨立人工或合格外部審查不得降級 Tier 2、`expected HEAD SHA` 合併）、`ADR-0003` 與 `ADR-0006`。

> 接續前請依 `.ai/RESUME.md` 重新核對遠端 refs 與現行授權；交接紀錄不授予新權限。
