# Project Memory

> 類型：Recent durable context。不是聊天紀錄或完整 changelog；只保存能讓後續任務少走彎路的近期成果。

## Current Focus
See `.ai/status.md`.

## Recent Outcomes

依 `.ai/CORE.md`，每次專案任務開始固定載入本節，不因當前任務表面相關性而跳過。（以下保留最近 9 筆成果；更早之 PR #1–#73 歷史紀錄已原樣移至 `.ai/archive/memory-2026-12-early.md`。）

### 2026-12-13 — AARM v1.0.0 跨平台 AI 框架首次安裝與專案初始化（`chore/install-aarm`）

- 目標：依使用者指令將官方 `hun186/ai-project-md-template`（v1.0.0 @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`）安裝並初始化於 `hun186/decision-model-engine`（base HEAD `670b0fb1cbcb4c432bb8992cc2ef743d7b8e15c1`）。
- 結果：依 `.ai/BOOTSTRAP.md` 補齊 37 份缺少的平台入口（`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`）與 `.ai/` 規範／模板檔；依現行程式、測試與 CI 初始化 `project`/`status`/`workflows`/`architecture`/`contracts`/`known_issues`/`handoff`/`evidence`；100% 保全原暫行 `.ai/{decisions,backlog,memory}.md` 與專案專屬交付閘門；早期 `memory.md`（PR #1–#73）原樣歸檔至 `.ai/archive/memory-2026-12-early.md`；`README.md` 判定 `ADEQUATE` 原樣保留；未建立 `.ai/resource-profile.md` 或 `.ai/logs/framework/`；未修改任何產品程式碼或依賴。
- 重要範圍：`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.ai/**`。
- 驗證：靜態核對模板檔清單（40/40）、入口 `.ai/CORE.md` 路由、相對路徑引用、無殘留未初始化占位符、無敏感資訊與完整 diff（`tool_observed`）；CPU `pytest` 與瀏覽器 E2E 由 PR Hosted CI 執行驗證，並須通過精確 HEAD 官方 Codex Code Review。
- 未驗證／限制：本地容器未預裝測試依賴，完整測試以 PR Hosted CI 為準；遠端 OPEN PR #84 同步修改 `.ai/backlog.md`，合併時須協調。
- 後續：見 `.ai/handoff.md` 與 `DME-001`。

### 歷史近期成果（原 `.ai/memory.md` PR #74–#82 原樣保留）

- #74 merged 57f27d3, 452 CPU PASS/browser loopback PASS/clean review. Local D3 annotation UI candidate: separate reviewer slot, draft progress, same-origin token, image/inventory hash, stale-write rejection, local lease and build exclusion. Dedicated actual Chromium test added pending CI. No public deployment/true blind isolation at filesystem level/real annotations or real model runs.

- #75 merged 00c9809 after 461 CPU PASS, both browser scripts PASS, clean review. D3 text matrix candidate explicit installed tags only, literal loopback, built-in synthetic fixtures, single worker, cap 16 (not measured). Existing System One typed/NOUL path; no formal backend activation or real inference. Tests pending. Existing vision continuation code fingerprints remain strict; no cross-version guarantee.

- #76 merged ac250cb, 479 CPU PASS, both browser scripts PASS, clean review. D3 quick local acceptance candidate covers typed text, contrasting synthetic image pixels and one-image 16-NOUL contract; reports metadata, control mismatch and HTTP/contract failures. No actual GPU/model evidence or automatic production activation. Tests pending.

- #77 merged 86e1178, 486 CPU PASS/both browser PASS/clean review. User explicitly rejects large procedural illustration quality benchmarks; candidate changes default to 20 smoke only with explicit inference flag. SeaDronesSee ODv2 local public photo import candidate (CC0 stated by authors, original files not acquired): positive-only scoped gold, source-group attestation, provenance and no precision/F1/accuracy claims. Actual dataset, source grouping and negative annotation pending; no real inference.

- #78 merged b275e41, 491 CPU PASS/both browser PASS/clean review. ODv2 acquisition references verified; container DNS failure. Source metadata grouping draft and not_used alias candidate only; actual source bytes, verified group count, real inference and negative review not delivered. No auto acceptance of group draft.

- #79 merged 33be861 (495 CPU PASS, both browser PASS, clean review). User approved 40-image pilot then 120 conditional on results. 40 actual AI photo-style panels packaged externally, 8 x 5, compatibility 16 and core8 manifest, provisional labels, unknown excluded, mixed generation families, low resolution. Core8 schema candidate only, no real inference or independent annotation. Tests pending.

- #80 merged a1dde25 after 500 CPU PASS and both browser steps/CLEAN. User requested direct LAN Ollama rather than tunnel. Candidate unifies D3 three entrypoints with existing explicit private HTTP policy; external image confirmation, no real-photo cleartext LAN, remote default no monitor/optional SSH, strict resume signature, no credentials/proxy/redirect or production enablement. Actual GPU/Windows/SSH pending; no claim of Pilot40 images uploaded.

- 2026-12-11 #82 MERGED 4b00e04d88011582c3c664bc98020aa011c62154; exact HEAD 9cbb733e53ef37300612072afd92168884a3064c, Hosted CPU 48752096509 (514 passed, 1 warning), browser 48752096531 (both scripts passed), official Codex Review clean, zero unresolved threads. Research Baseline V1: operator-supplied H100 LAN Ollama 0.40.21 Pilot40, 4 Q8_0 models, 160/160 requests, 1280 scores, 284 labeled decisions per model (73 positive, 211 negative, 36 unknown excluded). Micro F1 2B/4B/9B/27B = 94.20/95.89/96.60/94.52%; decisions/s = 36.91/18.54/15.84/6.53. Synthetic low-resolution images and provisional gold only; no GPU telemetry or independently verified real-world generalization. Frozen report archive docs/research/d3-maritime-pilot40; 40/40 image Git blob SHA and byte lengths independently matched in repository. Original DOCX is reproducible (SHA-256 19f72a9bc1597ef5bea7ca4bd6d5afb9e8265153d92c0fba53e2626b8db26c3c) but binary remains absent; previous local rebuild verified, current round verified metadata only. Both original and lightweight Word delivered separately. No production or threshold changes.

## Open Handoffs
See `.ai/handoff.md`.

## Archive Index

- 詳細索引見 `.ai/archive/README.md`（包含 `memory-2026-12-early.md`：2026-12-08 至 2026-12-10 之 PR #1–#73 原樣歷史紀錄）。
- 一般任務不讀 archive，除非 Current Focus／Recent Outcomes 明確引用或使用者要求追溯。

## 記錄準則

值得記錄：任務的可觀察結果與重要範圍、實際通過的驗證或具體未驗證原因、後續修改會用到的相容性／不變條件／教訓、尚未完成但已存在的交接。
不要記錄：完整命令輸出、聊天逐字稿、瑣碎檔名清單、無後續價值的失敗命令、秘密／個資／敏感 payload。

## 濃縮規則

符合任一條件時濃縮：超過 10 筆 Recent Outcomes、約 200 行、24 KB，或內容出現明顯重複／失效。移動舊條目至 `.ai/archive/memory-YYYY-MM.md` 並更新 `.ai/archive/README.md`。
