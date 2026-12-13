# Active handoff

- **Task ID**: none active（本輪已完成 PR #84–#90 交付並全部併入 `main`）
- **Target repo**: `hun186/decision-model-engine`
- **Target branch / Verified `main` HEAD SHA**: `main` @ `1c29515dca3024b8cd302022a1c04a6886f685dc`（本交接透過 `docs/checkpoint-pr88-90` PR 持久化）
- **Framework source**: `hun186/ai-project-md-template` @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`（tag `v1.0.0`）
- **Updated UTC**: `2026-12-13T09:18:00Z`
- **Open PRs**: none（0）
- **Remote branch hygiene**: `delete_branch_on_merge: true` 已啟用；遠端僅保留 `main` 與 3 個未合併舊分支（已完成唯讀稽核，未經授權不刪除）：
  1. `feat/request-model-usage`（`619ce2ad`，已關閉 PR #45）：已由合併之 PR #46 完全取代，建議可刪除。
  2. `feat/native-quality-dual-worker`（`91bd4be3`，已關閉 PR #61）：已由合併之 PR #62 完全取代，建議可刪除。
  3. `data/d3-maritime-pilot40`（`b6985cb3`，無 PR）：全 46 檔內容已完整存在於 `main`（唯一 SHA 差異 `data/D3_Maritime_Pilot40/labels-core8.csv` 僅為 CRLF vs `main` LF），建議可刪除。
- **Completed work in this round**:
  1. **PR #85**（merged `a0ec467231c61fc0fb12b99d07b3eb2243a1e2fb`）：安裝並初始化 AARM v1.0.0，啟用自動刪分支並清理 79 個已合併歷史分支。
  2. **PR #86**（merged `0a000a67e941f2c6b7cd9a5568c688edbcef6b8d`）：新增 `/v1/screen` 與 `/v1/screen/jobs*` 對外極簡整合端點、`Requirement` `{id, text}` 簡寫、`document_mode="auto"` 長文自動切窗（全 6 消費者統一）與大批次非同步上限（1,000 篇／100,000 配對）。
  3. **PR #84**（merged `e0b6409e3ce5755dced8299fe844bd376b8616ec`）：調解衝突並修正 `dme/h100_text_suite.py` 全生命週期 Ctrl+C 中斷持久化 P2 缺陷。
  4. **PR #87**（merged `901c9a0f54ccdf56a34417b855a539be9717202b`）：PR #84/#85/#86 AARM checkpoint。
  5. **PR #88**（merged `eed6e12b8f77bbd145d65e8786819aee40981101`）：升級 `/demo` Web UI 支援 `auto` 自動切窗、極簡 4 欄位 `/v1/screen/jobs` 呼叫模式與 `GET /demo/simple` 入口。
  6. **PR #89**（merged `467edddbd97e731b63317ea3219a2337f6f56b0c`）：完成 `DME-011` HTTP `.xlsx` 匯入／範本／匯出 API（`dme/excel_api.py`）與 `/demo` UI 整合（5 MiB 上限、threadpool 解析、畸形 ZIP/XML 與非法控制字元回傳 HTTP 422）。
  7. **PR #90**（merged `1c29515dca3024b8cd302022a1c04a6886f685dc`）：新增 `POST /v1/screen/one` 單篇便利端點與 `GET /v1/screen/jobs`、`GET /v1/jobs` 進程內任務列表端點（依提交新舊排序、`Cache-Control: no-store`）。
- **Next options**:
  - 待使用者核准後清理上述 3 個已完全被 `main` 涵蓋的遠端歷史分支。
  - 待授權 H100 主機就緒時執行 `python -m dme.h100_text_suite` 實機評測與 D3 Pilot40 後續高解析度雙審研究。
  - 依實際外部串接需求擴充 API（如持久佇列、認證／多租戶、歷史設計原件 `KI-004` 移轉）。
- **Authorization boundary**:
  - 遵循 `.ai/decisions.md`（`ADR-0002`）每輪上限 10 PR 與精確 HEAD Hosted CI + 官方 Codex Code Review + `expected HEAD SHA` 合併閘門；未另行授權不進行正式部署、正式敏感資料存取、外部教師傳輸、模型訓練或刪除未合併歷史分支。

> 接續前請依 `.ai/RESUME.md` 重新核對遠端 refs 與現行授權；交接紀錄不授予新權限。
