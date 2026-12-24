# Current status

> **AARM v1.1.6 upgrade candidate only** — baseline `54a0b3263695d7cbc5603cb826ef4e1430da5aea`, existing Draft PR #99 / branch `chore/aarm-v1.1.3-upgrade`, official Stable pin `43c804e65a2fbb14c54c90cd3414081c62d6a137` (v1.1.6), `PREPARED_PENDING_RUNTIME`. Current supplement: `docs/aarm-upgrade-v1.1.6.md`; prior v1.1.3 (`cea2290135489576c632b586ded68751c7fce116`) and v1.1.4 (`f0324e6637989f2e3b43da3e65659de90ebadb51`) reports/commits retained as historical evidence, not current results. The original product checkpoint below is historical (PR #97 merged); frozen PR #98 retained. Formal v1.0.0 remains active. No formal merge/retirement before applicable L1–L6 and bound owner approval. Recheck actual refs and valid authorization before resuming.
- Initialization: INITIALIZED
- Verified base SHA: 64005fb83bf43bedb3d62b3900da6c56c5321f9c (main; PR #96 merged)
- Current task IDs: `DME-011` / CSV result export (`feat/csv-result-export`, CI/Review pending)
- Focus:
  - PR #92（`/demo` 既有任務接續查看）、PR #95（任務排隊／執行／總耗時觀測）、PR #96（基礎切窗配對工作量與速率觀測）均已通過精確 HEAD Hosted CI 與官方 Codex Review CLEAN 並併入 `main`；詳見 `.ai/evidence.md`。
  - 本候選（`feat/csv-result-export`）新增零相依 CSV 結果匯出端點（`GET /v1/jobs/{job_id}/result.csv`、`GET /v1/screen/jobs/{job_id}/result.csv`，UTF-8 BOM + 公式前綴防護）與 `/demo` `#exportcsv` 匯出整合。
  - 已依 `.ai/FRAMEWORK_LOG.md` 於本機以 `NORMAL` 模式啟用 `.ai/logs/framework/`（僅記錄授權、由 `.git/info/exclude` 排除、不提交 Git、不含刪除授權）；暫不初始化 `.ai/resource-profile.md`。
  - 專案核心 P0 仍為真實 H100／中文業務語料對 Kev-9B 與 Clef-Flash 9B 實機評測，以及 D3 Pilot40 後續高解析度獨立影像與雙人獨立標註研究閘門。
- Next action: 驗證 `feat/csv-result-export` 精確 HEAD Hosted CI 與官方 Codex Code Review；H100 實機 P0 仍待授權環境執行。
- Updated UTC: 2026-12-13T10:43:00Z
