# Project Profile

> 類型：Current state。只描述目前有效的專案身份與範圍，不保存工作流水帳。

## Metadata

- AI 框架來源：`hun186/ai-project-md-template`
- 框架狀態：`UNIVERSAL_ACTIVE`
- 原始導入框架 Commit SHA：`7962d0b099e00fa29cb7b9a5f11273fed5d28c03`（tag `v1.0.0`，PR #85）
- 已採用選擇性更新：`v1.1.6`（Stable Release ID `495942921`，commit `43c804e65a2fbb14c54c90cd3414081c62d6a137`，template tree `1a4b7987624d3571220b997fbee9c722e6c742e4`；PR #99 合併於 `f62c022a0b1f402f74e7e4f860d5928f224db745`；已實測必要平台：Antigravity，其餘平台入口保留並標示 `UNVERIFIED`）
- 初始化狀態：`INITIALIZED`
- 最後查證日期：`2026-12-25` (UTC)
- 查證基準：repo `hun186/decision-model-engine`，branch `main`，base HEAD `f62c022a0b1f402f74e7e4f860d5928f224db745`
- 維護責任：`待確認`

## 一句話目的

Decision Model Engine (DME) 是一個獨立、API-first 且 local-first 的多面向決策與海事／文本基準評測引擎，透過 SystemOne（Kev-9B、Clef-Flash 9B 與實驗性 D3 基準路徑）對文本與靜態影像執行零樣本多面向機率判定與實機比較。

## 使用者與使用情境

- 主要使用者：內部研究人員、系統操作員與開發團隊（本地 PoC、H100／RTX 基準評測與外部子系統 API 整合）。
- 主要使用情境：
  - 透過 REST API（完整 `/v1/matches`、`/v1/jobs*` 或對外極簡 4 欄位 `/v1/screen`、`/v1/screen/one`、`/v1/screen/jobs*`）與 `/demo`、`/demo/simple` Web 介面，將文件與多面向蒐集要項比對為機率與判定結果（支援 `document_mode="auto"` 長文自動切窗與大批次非同步任務）。
  - 透過 HTTP Excel API（`/v1/excel/import`、`/v1/excel/template`、`/v1/{jobs,screen/jobs}/{job_id}/result.xlsx`）或本機 CLI（`dme.excel_io`）執行 `.xlsx` 匯入、範本產生與結果匯出。
  - 在本機或受控內網 H100／Ollama 環境執行 Kev／Clef／D3 原生多面向基準測試、循序文字套件（`dme.h100_text_suite`）、可恢復續跑、ETA 推估與統計診斷。
  - 執行長文本切窗、可選證據稽核（shadow / grouped / shared / recovery），以及 D3 靜態海事影像基準測試與單一審閱者本機標註介面（`dme.maritime_review_ui`）。
- 主要輸入：結構化／原始／極簡 4 欄位 JSON、`.xlsx` 工作簿、YAML 模型設定檔、合成／虛構海事影像與 manifest CSV/JSON。
- 主要輸出：JSON 決策機率與匹配結果（完整或扁平 `matches`）、可選證據定位與用量觀測、基準測試結果／彙總報告、`.xlsx` 匯出檔與海事審閱 CSV。

## 目標

- 提供獨立於 `text-category-profiler`、GLM 與 SRAF 的 API-first、local-first 決策服務（P0 後端為 Kev-9B v2 與 Clef-Flash 9B，BF16、零樣本）。
- 建立可重現、可稽核的本機與 H100 實機比較、模型身分預檢、安全續跑、資源節流與證據診斷工具鏈。
- 支援 D3 靜態海事影像與原生文本受控基準研究，並嚴格區分合成測試替身（test double）與真實模型實機推論。

## 非目標

- 不做正式環境部署（production deployment）、多租戶隔離、TLS 終端或公開網際網路暴露。
- 不存取正式敏感業務資料、不將資料外傳至外部教師模型（external teacher-model transmission）。
- 在無實測需求與另行核准前，不進行模型訓練（no model training）或人工蒐集正式語料；不自動啟用未經獨立驗收的自適應策略或正式模型切換。

## 技術與執行環境

| 面向 | 目前狀態 | 證據位置 |
| --- | --- | --- |
| 主要語言 | Python `>=3.10`（CI 使用 Python `3.11`） | `pyproject.toml`, `.github/workflows/ci.yml` |
| Framework / runtime | FastAPI `>=0.115,<1`, Pydantic `>=2.9,<3`, httpx `>=0.27,<1`, uvicorn `>=0.30,<1`, PyYAML `>=6,<7` | `pyproject.toml` |
| 套件與 lockfile | `setuptools>=68`（`pyproject.toml`）；無 lockfile；可選 extras：`excel`（openpyxl）、`vision`（Pillow）、`test`（pytest + openpyxl + Pillow）；瀏覽器 E2E 額外安裝 `playwright>=1.49,<2` + Chromium | `pyproject.toml`, `.github/workflows/browser-e2e.yml` |
| 儲存與外部服務 | 無正式資料庫；進程內受限非同步任務佇列、本機檔案／OS writer lease；上游依賴本機或受控 HTTPS（或明確合成基準用 RFC1918 HTTP）之 SystemOne / Ollama 端點 | `dme/api.py`, `dme/core.py`, `dme/jobs.py`, `dme/native_output_lock.py` |
| 支援平台 | Linux（Hosted CI `ubuntu-latest`）；操作員亦於 Windows 遠端存取 H100 Ollama（Windows 實機驗收部分仍待補齊） | `.github/workflows/ci.yml`, `docs/h100-windows-remote-benchmark.md` |

## Repository 地圖

只列會影響任務路由的主要位置，不完整列出整棵目錄樹。

| 路徑 | 責任 | 何時優先查看 |
| --- | --- | --- |
| `dme/` | 核心匹配引擎、FastAPI 服務（完整／極簡／Excel API）、非同步任務、原生與 D3 基準 CLI、證據與生成研究模組、海事審閱 UI | 任何功能實作、契約或 bug 調查 |
| `tests/` | 單元／契約測試（`test_*.py`）與 Playwright 瀏覽器 E2E（`browser_demo.py`, `browser_maritime_review.py`） | 修改前後確認測試覆蓋與契約 |
| `config/` | 模型設定檔與基準設定範例（`model-profiles.example.yaml`, `benchmark.example.json`） | 修改模型設定、端點池或基準參數 |
| `demo/` | 合成中文／英文 PoC 與規模測試 fixture（`input.json`, `scale_input.json`, `gold.json` 等） | 驗證匹配與 demo 流程 |
| `scripts/` | Kev 與 Clef 模型服務啟動腳本（`launch_kev.sh`, `launch_clef.sh`） | 查核模型啟動與固定版本審查規則 |
| `specs/` | 初期 MVP 規格（`specs/mvp.md`） | 追溯初始設計限制與待移轉歷史文件 |
| `docs/` | 各子系統設計、整合 API 指南、基準 runbook、實測與觀測基準報告、`docs/research/d3-maritime-pilot40/` 歸檔 | 查核特定子系統契約、研究基線與操作流程 |
| `data/` & `benchmark/` | 合成 PoC／Pilot40 測試資料與已歸檔操作員基準產物 | 查核歷史實測基線（勿誤當正式業務資料） |
| `.github/workflows/` | Hosted CI（`ci.yml`）與瀏覽器 E2E（`browser-e2e.yml`） | 確認必要自動化驗證與版本 |
| `.ai/` | AARM 共用代理人核心、專案知識、決策、待辦、記憶、狀態、證據索引與歸檔 | 每次任務起始載入與交接 |

## 主要入口

| 入口類型 | 路徑／命令 | 用途 | 狀態 |
| --- | --- | --- | --- |
| HTTP API + Demo UI | `uvicorn dme.api:app --host 127.0.0.1 --port 9012` | DME 主服務（`/health`, `/v1/runtime`, `/v1/matches`, `/v1/screen`, `/v1/screen/one`, `/v1/screen/jobs*`, `/v1/jobs*`, `/v1/excel/*`, `/v1/requirements/compile`, `/demo`, `/demo/simple`） | Active（需 `DME_API_KEY`） |
| 模型 Wrapper API | `dme/clef_server.py`（由 `scripts/launch_clef.sh` 啟動） | Clef-Flash 9B BF16 CUDA SystemOne `/v1/systemone` wrapper | Active（真實 GPU 驗收待補） |
| 基礎與配對基準 CLI | `python -m dme.benchmark`, `dme.acceptance`, `dme.compare_models`, `dme.preflight` | Kev／Clef 單機與配對基準及身分預檢 | Active |
| H100 原生矩陣與循序套件 CLI | `python -m dme.native_matrix`, `dme.native_matrix_summary`, `dme.ollama_capabilities`, `dme.h100_text_suite` | 多模型原生矩陣、循序 Kev/Clef 9B 品質套件、續跑、ETA、彙總與 Ollama 能力探測 | Active（實機驗收待補） |
| D3 海事影像與文本 CLI / UI | `python -m dme.d3_vision_benchmark`, `dme.d3_acceptance`, `dme.maritime_dataset`, `dme.maritime_public`, `dme.maritime_review_ui` | D3 靜態影像基準、快速驗收、資料集整理與本機單人審閱 UI | Active（研究／候選） |
| Excel I/O CLI & HTTP | `python -m dme.excel_io`、`POST /v1/excel/{import,template}`、`GET /v1/{jobs,screen/jobs}/{job_id}/result.xlsx` | 本機與線上 `.xlsx` 匯入、範本與結果匯出（需 `.[excel]`） | Active |
| 證據與生成實驗 CLI | `dme.evidence_benchmark`, `dme.evidence_compare`, `dme.generative*`, `dme.parallel_benchmark`, `dme.stress_scale`, `dme.context_calibration` | 證據策略比較與研究性生成基線（B–E 屬 research-only） | Experimental / Research |

## 事實來源

1. `dme/` 原始碼與 Pydantic 模型定義（`dme/core.py`, `dme/api.py`, `dme/simple_api.py`, `dme/excel_api.py`, `dme/native_model_contract.py` 等）。
2. `tests/` 契約測試與 Playwright E2E 腳本，以及 `.github/workflows/{ci.yml,browser-e2e.yml}`。
3. `pyproject.toml` 套件與依賴聲明。
4. `docs/` 與 `docs/research/d3-maritime-pilot40/` 基準與研究歸檔。
5. `.ai/` 共用專案知識、決策（`decisions.md`）、待辦（`backlog.md`）與證據索引（`evidence.md`）。

## 資料、模型與產物邊界

- 應提交 Git：`dme/`、`tests/`、`docs/`、`config/*.example.*`、`demo/` 合成 fixture、`scripts/`、`specs/`、`.github/`、`.ai/` 共用框架與非敏感專案知識、經明確歸檔的非敏感研究基準（如 `docs/research/d3-maritime-pilot40`）。
- 不應提交 Git：`.venv/`、`__pycache__/`、`.pytest_cache/`、`*.egg-info/`、`benchmark-results*.json`、`.env`、`config/private/`、`benchmark/d3-*/`（見 `.gitignore`），以及已於本機 `NORMAL` 模式啟用並由 repo-local `.git/info/exclude` 排除之 `.ai/logs/framework/` 原始活動紀錄（僅記錄授權、不自動上傳、不提交、不含刪除授權）。
- 可供測試的最小 fixture：`demo/input.json`（32 篇虛構中文文本、10 條要項、20 面向、640 預期判定）、`demo/gold.json`、`demo/input_en_questions.json`、`demo/scale_input.json`、`demo/requirements_long.txt`。
- 大型／敏感資料位置：本 repo 嚴禁提交正式業務敏感資料、API key、私密端點或真實人員個資；私人本機設定放 `config/private/`（已於 `.gitignore` 忽略）。註：repo 根目錄目前追蹤 `D3_Maritime_Pilot40.zip`（虛構合成測試影像壓縮檔）。

## 外部系統與相鄰專案

| 系統／專案 | 本專案依賴方式 | 交接契約 | 可用性／限制 |
| --- | --- | --- | --- |
| SystemOne 上游服務（Kev / Clef / Ollama D3） | HTTP `POST /v1/systemone`（`dme/core.py`） | JSON `{model, state, questions}` -> `{answers, truncated?}`；`noul` 機率 `[0, 1]` | 預設 loopback；遠端須 HTTPS（僅明確合成基準旗標允許 RFC1918 HTTP 且禁帶憑證） |
| `text-category-profiler` / GLM / SRAF | 明確獨立，無執行期程式碼依賴；僅參考離線 GLM 端點清冊格式與歷史設計背景 | 離線 YAML 設定檔（`config/model-profiles.example.yaml`），不自動啟用 | 歷史設計原件尚待移轉 |
| `hun186/ai-project-md-template` | AARM 代理人輔助框架唯一官方模板來源 | Markdown 協定（`.ai/CORE.md` 等），手動授權更新 | 僅唯讀參考，不跨 repo 寫入 |

## 重要限制與不變條件

- **專案專屬交付閘門（源自 `.ai/decisions.md` `ADR-0002`、`ADR-0007`）**：每輪自主開發上限 10 PR；合併前須確認精確當前 PR HEAD SHA、Hosted CI（CPU + Browser E2E）成功、精確 HEAD 獨立審查完成且無未解 finding／thread（官方 Codex Code Review 可用時優先、可於後續配額恢復時補做，但不作單一品牌硬鎖；高風險 Tier 3 PR 須採獨立人工審查或合格外部獨立審查，不得以 Tier 2 子代理人備援取代；一般低風險 PR 於外部審查不可用時可依 `.ai/DELIVERY.md` 採獨立人工審查或誠實標註之 Tier 2 備援）、無衝突並以 expected HEAD SHA 合併。禁止繞過閘門或捏造測試結果。
- **證據誠實原則**：絕不將 CPU mock、合成標籤或測試替身（test double）當成真實 GPU／模型推論品質或正式業務準確率。
- **安全與範圍邊界**：未另行授權前，禁止正式環境部署、正式敏感資料存取、外部教師模型傳輸或模型訓練；遠端一般服務端點強制 HTTPS，禁止經由基準內網 HTTP 傳送 API key。
- **知識維護原則（`ADR-0006`）**：常規知識更新與 Checkpoint 優先併入既有功能 PR，避免無實質必要之獨立文件 PR；但重要里程碑、中斷及上下文壓縮前仍須確實保存。暫不初始化 `.ai/resource-profile.md`。

## 待確認事項

- [ ] 授權條款（License）尚未在 repo 中定義。
- [ ] 維護責任人／團隊分工尚未明確記錄。
- [ ] 歷史設計原件（`text_category_profiler_Decision_Model_技術討論文件.docx`、`text_category_profiler_decision_model_agent_handoff.md`）與 Pilot40 原始 DOCX 二進位檔仍待移轉／決定去向。
- [ ] 真實 H100／中文業務語料對 Kev-9B 與 Clef-Flash 9B 的正式評估與獨立海事影像實拍／高解析度雙人盲審仍待執行。

## 維護規則

- 專案目的、範圍、主要技術、入口或 repository 地圖改變時原地更新。
- 不追加日期型變更紀錄；變更結果寫入 `memory.md`，重大取捨寫入 `decisions.md`。
- 任何「待確認」在取得證據後應改成事實或刪除，不要永久保留模糊占位符。
