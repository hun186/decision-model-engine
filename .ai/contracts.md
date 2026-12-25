# Interface Contracts

> 類型：Current state。記錄需要相容、可被其他模組或系統依賴的介面；不限於 HTTP API。

## 契約範圍

本專案有效介面契約涵蓋：
- HTTP API（`dme/api.py`, `dme/web.py`, `dme/clef_server.py`, `dme/maritime_review_ui.py`）
- 上游 SystemOne JSON 協定（`dme/core.py`, `dme/native_model_contract.py`）
- CLI 基準測試、續跑與輸出產物格式（`dme/native_matrix.py`, `dme/d3_vision_benchmark.py`, `dme/excel_io.py` 等）
- 設定檔與資料集 Schema（YAML model profiles、benchmark config、海事 manifest CSV/JSON）

## 契約索引

| ID | 類型 | 名稱 | Producer／Owner | Consumer | 權威定義 | 穩定性 |
| --- | --- | --- | --- | --- | --- | --- |
| `CONTRACT-001` | HTTP API | DME Decision & Jobs API (`/v1/*`, `/health`, `/demo*`) | `dme/api.py`, `dme/web.py` | 本機 Demo UI、API 整合客戶端、測試 | `dme/api.py`, `dme/core.py` | Active (PoC `0.1.0`) |
| `CONTRACT-002` | HTTP Client/Server | SystemOne Inference Contract (`POST /v1/systemone`) | 上游 Kev / Clef / Ollama / `dme/clef_server.py` | `dme/core.py:SystemOneBackend` | `dme/core.py`, `dme/clef_server.py`, `dme/native_model_contract.py` | Stable (pinned) |
| `CONTRACT-003` | CLI & Artifact | Native Matrix & D3 Benchmark / Resume / Lock Contract | `dme/native_matrix.py`, `dme/d3_vision_benchmark.py`, `dme/vision_resume.py`, `dme/native_resume.py` | 操作員、彙總 CLI（`dme.native_matrix_summary`）、統計分析 | 對應模組原始碼與 `tests/test_native_*.py`, `tests/test_d3_*.py` | Active (Strict signature) |
| `CONTRACT-004` | Local Web / File | D3 Maritime Review UI & Dataset / Excel / Config Schemas | `dme/maritime_review_ui.py`, `dme/maritime_dataset.py`, `dme/excel_io.py`, `dme/model_profiles.py` | 單一審閱者瀏覽器、操作員本機工作流 | `dme/maritime_review_ui.py`, `dme/model_profiles.py`, `config/*.example.*` | Active |

## 通用相容性規則

- 核心原生路徑與現有 schema（如 `demo/input.json`、Stress40、D3 16 題與 core8 manifest）維持向後相容；新策略（證據模式、生成研究路徑、YAML profiles、RFC1918 合成基準 HTTP）一律 opt-in，不改寫預設行為。
- 錯誤與失敗語意採 fail-closed：截斷、缺漏題目、無效機率或簽章不符一律拒絕，不靜默回退或產出部分結果。
- 編碼統一 UTF-8；支援中文（`zh`）與英文（`en`）提問語言；日期採 ISO `YYYY-MM-DD`。
- 敏感資訊規則：`DME_API_KEY` 與上游 Bearer key 僅透過環境變數與 HTTP `Authorization` header 傳遞；`/v1/runtime` 回應固定 `Cache-Control: no-store`；基準內網 HTTP 嚴禁攜帶 API key。

## 契約詳細內容

### `CONTRACT-001` — DME HTTP API 與 Demo 介面

- 類型：HTTP REST API（FastAPI）+ HTML Demo
- 狀態：`Stable`（PoC `0.1.0`）
- 權威定義：`dme/api.py`, `dme/simple_api.py`, `dme/excel_api.py`, `dme/csv_api.py`, `dme/core.py`, `dme/jobs.py`, `dme/web.py`
- Producer／Owner：`dme/api.py`, `dme/simple_api.py`, `dme/excel_api.py`, `dme/csv_api.py`
- Consumer：本機測試、`/demo` 瀏覽器前端、操作員與外部子系統服務串接
- 端點一覽：
  - `GET /health`：不需認證，回傳 `{"status": "process_alive", "model_readiness": "not_checked"}`。
  - `GET /v1/runtime`：需 Bearer 認證，回傳進程內並發寬度、預設批次、題目上限、忙碌狀態與呼叫觀測。
  - `POST /v1/matches`：需 Bearer 認證，輸入 `MatchRequest`（支援結構化要項與 `{"id", "text"}` 簡寫、支援 `document_mode: whole | chunked | auto`），回傳同步多面向匹配結果。
  - `POST /v1/screen`、`POST /v1/screen/one`：需 Bearer 認證，對外極簡同步篩選端點（多篇 4 欄位或單篇 `document_id` + `document_text`，預設 `document_mode: "auto"`，禁止未知欄位，回傳扁平 `matches` 列表）。
  - `POST /v1/requirements/compile`：需 Bearer 認證，輸入 `CompileRequest`（`mode: explicit_sections | raw_direct`），回傳編譯後要項與 `source_spans`。
  - `GET /v1/jobs`、`POST /v1/jobs`（202）、`GET /v1/jobs/{job_id}`、`GET /v1/jobs/{job_id}/result`、`GET /v1/jobs/{job_id}/result.csv`、`GET /v1/jobs/{job_id}/result.xlsx`、`POST /v1/jobs/{job_id}/cancel`（202）：需 Bearer 認證，進程內受控大批次非同步匹配（`AsyncMatchRequest`，上限 1,000 篇／100,000 實際配對；查詢回傳 `progress_percent` 與 `result_format: "match"`）。
  - `GET /v1/screen/jobs`、`POST /v1/screen/jobs`（202）、`GET /v1/screen/jobs/{job_id}`、`GET /v1/screen/jobs/{job_id}/result`、`GET /v1/screen/jobs/{job_id}/result.csv`、`GET /v1/screen/jobs/{job_id}/result.xlsx`、`POST /v1/screen/jobs/{job_id}/cancel`（202）：需 Bearer 認證，對外極簡大批次非同步篩選（上限 1,000 篇／100,000 實際配對，與 `/v1/jobs` 共用佇列／鎖但依 `result_format: "screen"` 隔離，完成後回傳扁平 `matches`、零相依 UTF-8 BOM CSV 或 `.xlsx`）。
  - `POST /v1/excel/import`、`POST /v1/excel/template`：需 Bearer 認證與選用 `openpyxl`（未安裝回 `501`），串流上限 5 MiB（超限 `413`），以 `run_in_threadpool` 解析 `.xlsx` 並攔截公式／損壞 ZIP／非法 XML 控制字元（`422`）。
  - `GET /`（`307` 重導向至 `/demo`，`include_in_schema=False`）、`GET /demo`, `/demo/input`, `/demo/simple`, `/demo/scale`, `/demo/requirements-text`：示範介面與合成範例載入（`/demo` 含手動點擊查詢 `/v1/runtime` 按鈕，不自動輪詢）。
- Additive 任務快照欄位（PR #95 / PR #96 / PR #100 merged）：`queue_seconds`、`execution_seconds`（未開始為 null）、`age_seconds`、`total_window_pairs`、`completed_window_pairs`、`window_pair_progress_percent`、`window_pairs_per_second`（未滿一秒或無完成工作為 null），終態凍結；基礎切窗×面向計數，不含額外證據稽核與補救題，非 GPU 純推論時間。PR #100（`0a528c007f`）已併入 `estimated_remaining_seconds`：running 且未要求取消、執行至少一秒、有已完成及剩餘基礎配對時以目前任務未四捨五入之執行時間與完成配對估算；完成為 0，其他情況 null（含已完成全部基礎配對但尚未產出結果）。粗估非歷史校準、排隊 ETA 或承諾時間。
- 驗證與約束：同步上限 1–100 篇文件、≤10,000 實際 window×aspect 配對；非同步上限 1–1,000 篇文件、≤100,000 實際配對且單篇 ≤10,000 配對；`whole` 模式單文 ≤24,000 字元（`auto` 超過 24,000 字自動切窗，最大 120,000 字元）；`requirements` 1–100 條、`threshold` `(0.5, 1.0]`；CSV 匯出不需 `openpyxl`，強制 UTF-8 BOM 與公式前綴中和防護。
- 錯誤語意：`401` 未授權、`404` 任務不存在（含跨格式隔離查詢）、`409` 結果未就緒、`413` Excel 上傳超過 5 MiB、`422` 驗證／批次／payload／工作簿超限、`429` worker 忙碌或佇列滿、`501` 未安裝 `openpyxl`（僅 Excel 端點）、`502` 上游後端失敗。
- 契約測試：`tests/test_poc.py`, `tests/test_jobs.py`, `tests/test_simple_api.py`, `tests/test_excel_api.py`, `tests/test_csv_export.py`, `tests/test_web.py`, `tests/test_raw_requirement.py`, `tests/test_requirement_text.py`, `tests/test_service_budget.py`, `tests/browser_demo.py`。

### `CONTRACT-002` — SystemOne 上游推論契約

- 類型：HTTP JSON 推論協定
- 狀態：`Stable`
- 權威定義：`dme/core.py:SystemOneBackend`, `dme/clef_server.py`, `dme/native_model_contract.py`
- Producer／Owner：上游 Kev / Clef / Ollama 服務及本 repo 之 `dme/clef_server.py`
- Consumer：`dme/core.py:SystemOneBackend`
- 輸入：`POST <base_url>/v1/systemone`，JSON `{"model": str, "state": str, "questions": dict[qid, spec]}`；單次題目數受 `QUESTION_CAPS[provider]` 約束。
- 輸出：JSON `{"answers": {qid: {"type": "noul", "noul": float}} | typed, "truncated"?: bool}`。
- 驗證與約束：`truncated` 為真、回答鍵集合不完全相符、`noul` 非 `[0, 1]` 有限浮點數均拋出 `ValueError`；`dme/clef_server.py` 僅接受 `text/noul` 且啟動須檢查 40 字元 `CLEF_MODEL_REVISION` 與 `CLEF_MODEL_PATH` basename 一致。
- 安全與敏感資訊：遠端預設強制 HTTPS，禁用 redirect 與環境變數代理；僅明確合成基準旗標允許 RFC1918 HTTP 且禁止帶 key；D3 provider 僅供顯式基準旗標且禁帶 key。
- 契約測試：`tests/test_poc.py`, `tests/test_clef_server.py`, `tests/test_typed_backend.py`, `tests/test_benchmark_connection.py`。

### `CONTRACT-003` — 原生矩陣與 D3 基準／續跑契約

- 類型：CLI、JSON Checkpoint、OS Writer Lease
- 狀態：`Active`（嚴格簽章版本綁定，不保證跨版本續跑）
- 權威定義：`dme/native_matrix.py`, `dme/native_resume.py`, `dme/native_output_lock.py`, `dme/d3_vision_benchmark.py`, `dme/vision_resume.py`, `dme/d3_acceptance.py`
- Producer／Owner：對應基準 CLI 模組
- Consumer：`dme/native_matrix_summary.py`, `dme/vision_statistics.py`, 操作員
- 驗證與約束：
  - 續跑比對有效 plan、程式碼指紋、Python 版本、端點簽章、fixture／明細校驗碼與當前伺服器模型 digest；僅重用完整配對 lane／完整單圖請求；新結果一律寫入新目錄，來源目錄唯讀。
  - 異常中斷回收須有本機 OS writer lease（`native_output_lock.py`）與明確操作員停止確認；忽略孤兒檔，受損 fail-closed。
  - D3 預設海事基準支援 16 題與 `core8` manifest schema；公開實拍 schema 禁止於內網明文 HTTP 傳輸。
- 契約測試：`tests/test_native_*.py`, `tests/test_d3_*.py`, `tests/test_vision_statistics.py`。

### `CONTRACT-004` — D3 本機審閱 UI、Excel CLI 與設定檔契約

- 類型：本機 Web UI + 檔案 Schema
- 狀態：`Active`
- 權威定義：`dme/maritime_review_ui.py`, `dme/maritime_dataset.py`, `dme/excel_io.py`, `dme/model_profiles.py`, `dme/benchmark_config.py`
- Producer／Owner：對應模組
- Consumer：本機單一審閱者瀏覽器、本機操作員
- 驗證與約束：
  - `maritime_review_ui` 限 loopback，提供 `GET /`, `/api/state`, `/api/image/{image_id}`, `POST /api/save`，具同源 token、樂觀版號（stale-write rejection）、原子寫入與合作鎖；僅操作指定 CSV。
  - `config/model-profiles.example.yaml` 與 `config/benchmark.example.json` 僅為範例，不自動啟用未經明確指定的外部端點清冊；私密設定放 `config/private/`。
- 契約測試：`tests/test_maritime_review_ui.py`, `tests/test_maritime_dataset.py`, `tests/test_excel_io.py`, `tests/test_model_profiles.py`, `tests/test_benchmark_config.py`, `tests/browser_maritime_review.py`。

## Deprecated／Migration

| 舊契約 | 替代契約 | 過渡方式 | 移除條件／日期 |
| --- | --- | --- | --- |
| 暫行 `.ai/{decisions,backlog,memory}.md`（無根入口與完整協定） | 官方 AARM 通用框架（`hun186/ai-project-md-template` v1.0.0） | 原地整合並保全全部既有決策、待辦與歷史記憶 | 待本次安裝提交／合併後生效 |

## 維護規則

- 介面實作改變時同步更新 current contract 與 contract test。
- 不以 README 範例取代 schema、parser 或測試等權威定義。
- 若需要破壞性變更，先記錄 consumer、遷移路徑與相容性決策；必要時新增 `decisions.md` 紀錄。
- 過時細節不追加日期流水帳；原地更新，並透過 Git 或 decision 追溯原因。
