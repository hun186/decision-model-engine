# Architecture

> 類型：Current state。描述目前有效的系統模型；不要追加按日期排列的改動紀錄。

## 系統邊界

- 系統負責：
  - 提供獨立、API-first、local-first 的多面向決策匹配引擎（同步與受限進程內非同步任務）與 `/demo` 互動展示頁。
  - 提供 SystemOne 上游模型（Kev、Clef 及實驗性 D3 基準路徑）的客戶端契約驗證、切窗、批次派送、預算與並發控管、身分預檢及可選用量觀測。
  - 提供 H100／本機原生基準矩陣、可安全續跑、OS 寫入租約（writer lease）、歷史 ETA 估計、證據稽核／研究性生成比較，以及 D3 靜態海事影像基準與單人本機標註審閱 UI。
- 系統不負責：
  - 正式環境部署、TLS 終端、多租戶認證授權、跨進程／跨專案 GPU 準入控管或重啟可恢復的持久化任務佇列。
  - 正式業務敏感資料儲存、外部教師模型傳輸、自動模型下載／訓練或未經獨立驗收的自動策略／門檻切換。
- 上游：呼叫端 HTTP 客戶端、操作員 CLI、本機 Excel 檔案、YAML 模型設定檔、虛構／外部海事影像與 manifest CSV/JSON。
- 下游：本機或受控上游 SystemOne／Ollama 模型端點（`POST /v1/systemone`）、本機檔案系統基準產物與匯出檔。

## 高階元件

| 元件／模組 | 責任 | 輸入 | 輸出 | 主要位置 |
| --- | --- | --- | --- | --- |
| 核心匹配與 SystemOne 客戶端 | 請求驗證、長文切窗、題目批次派送、多文件並發排程、端點池、服務執行預算與 SystemOne 呼叫驗證 | `MatchRequest`、上游端點與模型設定 | 各文件／面向機率與匹配判定結果、可選用量摘要 | `dme/core.py`, `dme/chunks.py`, `dme/batch_dispatch.py`, `dme/document_scheduler.py`, `dme/service_budget.py`, `dme/endpoint_pool.py`, `dme/model_profiles.py`, `dme/model_usage.py`, `dme/context_budget.py`, `dme/context_calibration.py`, `dme/strategy_advisory.py` |
| HTTP API、非同步任務與 Demo Web | Bearer 驗證、同步 `/v1/matches`、極簡 `/v1/screen` & `/v1/screen/one`、要項編譯、進程內受限非同步 `/v1/jobs*` & `/v1/screen/jobs*`（含列表）、執行期狀態與 `/demo`、`/demo/simple` 介面 | HTTP JSON 請求與 Bearer token | HTTP JSON 回應（完整或扁平 `matches`）與 `/demo` HTML | `dme/api.py`, `dme/simple_api.py`, `dme/jobs.py`, `dme/web.py`, `dme/requirement_text.py` |
| 證據稽核與生成研究路徑 | 可選多窗證據定位（shadow / grouped / shared / recovery）、診斷指標與研究性生成方法（B–E，預設關閉） | 匹配結果、切窗文本與基準 gold | 獨立證據區塊、診斷報告與比較指標（不改寫基線判定） | `dme/shadow_evidence.py`, `dme/shared_audit.py`, `dme/shared_grouped_audit.py`, `dme/evidence_*.py`, `dme/generative*.py` |
| 原生矩陣、續跑、鎖定與 ETA | 多模型多批次探測與品質矩陣、循序 Kev/Clef 9B 品質套件、嚴格簽章續跑、異常中斷回收、OS 寫入鎖、worker 狀態快照與歷史 ETA | 模型標籤、合成資料集、既有終態產物與設定檔 | 基準 JSON／checkpoint、彙總報告與進度輸出 | `dme/native_matrix.py`, `dme/h100_text_suite.py`, `dme/native_matrix_summary.py`, `dme/native_resume.py`, `dme/native_eta.py`, `dme/native_output_lock.py`, `dme/native_worker_status.py`, `dme/native_model_contract.py`, `dme/benchmark*.py`, `dme/parallel_benchmark.py`, `dme/acceptance.py`, `dme/compare_models.py`, `dme/preflight.py`, `dme/ollama_capabilities.py`, `dme/stress_scale.py` |
| D3 海事影像／文本與審閱 UI | 單圖 16 題（與 core8）海事基準、快速驗收、統計診斷（Wilson／bootstrap）、資料集準備與單人本機標註 UI | 合成／外部虛構影像、manifest CSV/JSON、Ollama 端點 | D3 評測 JSON、統計摘要、匿名審查包與標註 CSV | `dme/d3_vision_benchmark.py`, `dme/d3_acceptance.py`, `dme/vision_resume.py`, `dme/vision_statistics.py`, `dme/maritime_*.py` |
| 模型 Wrapper 與本機／HTTP I/O | Clef-Flash 9B BF16 CUDA 本地 SystemOne 服務包裝、模型啟動腳本、本機與 HTTP `.xlsx` 匯入／範本／結果匯出 | 審查後本地模型權重快照或 `.xlsx` 二進位檔（HTTP 上限 5 MiB） | `/v1/systemone` 回應或 JSON／`.xlsx` 轉換結果 | `dme/clef_server.py`, `dme/excel_io.py`, `dme/excel_api.py`, `scripts/launch_kev.sh`, `scripts/launch_clef.sh` |

## 主要資料流

1. **同步／非同步文本決策匹配**：
   1. 客戶端攜帶 `Authorization: Bearer <DME_API_KEY>` 呼叫完整端點（`POST /v1/matches`、`POST /v1/jobs`）或對外極簡端點（`POST /v1/screen`、`POST /v1/screen/one`、`POST /v1/screen/jobs`）。
   2. `dme/api.py`／`dme/simple_api.py` 以 `hmac.compare_digest` 驗證金鑰，經 `ServicePolicy.prepare` 檢核題目批次上限並取得進程內 `Lock`（忙碌回 `429`）；非同步任務與 `/v1/jobs` 共用佇列並依 `result_format`（`match`／`screen`）隔離。
   3. `dme/core.py:match` 透過共用 `core.document_windows()` 依 `document_mode`（`whole`、`chunked` 或 `auto`，>24,000 字自動切窗）切窗，經 `document_scheduler` 與 `batch_dispatch` 派送問題至 `BudgetedBackend` / `SystemOneBackend`。
   4. `SystemOneBackend` 呼叫上游 `POST /v1/systemone`，嚴格驗證無 `truncated`、回答鍵完整、機率為有限數值 `[0, 1]`；任何失敗整筆 fail-closed（API 回 `502`，不接受部分結果）。
   5. 若啟用可選 `evidence_mode`（與 `recovery_question_budget`），於獨立證據區塊執行切窗稽核與有限補救，不改寫原始分類基線。
2. **原生／D3 基準與續跑**：
   1. CLI 解析設定、檢查端點安全策略（loopback 或明確授權之合成基準 RFC1918 HTTP）、執行模型身分預檢並取得本機 OS writer lease（`native_output_lock.py`）。
   2. 若指定續跑來源，嚴格驗證來源簽章、檔案校驗碼與當前模型 digest；僅重用完整配對 lane／影像請求，且固定輸出至新目錄，來源目錄維持唯讀。
   3. 執行探測／品質案例並定期寫入 checkpoint 與彙總報告；將重用結果與新會話吞吐量分開統計。

## 依賴方向與模組邊界

- `dme/api.py` 整合 `dme/simple_api.py`、`dme/excel_api.py`、`dme/core.py`、`dme/jobs.py`、`dme/service_budget.py`、`dme/web.py`、`dme/requirement_text.py`；核心邏輯模組（`core.py`, `excel_io.py`）不反向依賴 FastAPI。
- `dme/native_model_contract.py` 集中定義 provider 題目上限（`QUESTION_CAPS`）與 D3 標籤／端點驗證，供核心與基準模組共用。
- 研究性生成證據（`dme/generative*.py`）與獨立基準 CLI 不修改正式同步／非同步核心預設路徑。
- 禁止於非基準服務路徑開啟明文內網 HTTP；禁止在無顯式 `benchmark_d3=True` 與空 API key 檢查下啟用 D3 provider。

## 核心資料模型與狀態

| 名稱 | 意義 | 擁有者 | 儲存／生命週期 | 權威定義 |
| --- | --- | --- | --- | --- |
| `Aspect`, `Requirement`, `Document`, `MatchRequest`, `AsyncMatchRequest` | 多面向決策匹配輸入契約與資源上限驗證（含 `{id, text}` 簡寫與 `auto` 切窗） | `dme/core.py` | 請求期間記憶體內 | `dme/core.py` |
| `ScreenRequest`, `SingleScreenRequest`, `AsyncScreenRequest` | 對外極簡 4 欄位整合請求契約（`extra="forbid"`） | `dme/simple_api.py` | 請求期間記憶體內 | `dme/simple_api.py` |
| `CompileRequest` | 原始／顯式章節要項編譯請求 | `dme/api.py` | 請求期間記憶體內 | `dme/api.py`, `dme/requirement_text.py` |
| `Jobs` 狀態 | 進程內受限非同步任務佇列、進度、單調序號列表與合作式取消（依 `result_format` 隔離） | `dme/jobs.py` | 進程記憶體（重啟即失） | `dme/jobs.py` |
| `ServicePolicy` / `ModelProfile` | YAML 定義之端點、題目批次與並發預算 | `dme/service_budget.py`, `dme/model_profiles.py` | 啟動載入 | `dme/model_profiles.py`, `dme/service_budget.py` |
| 基準 Matrix / Resume / Lease 產物 | 案例結果、checkpoint、簽章與 OS 寫入鎖 | `dme/native_matrix.py`, `dme/h100_text_suite.py`, `dme/native_resume.py`, `dme/vision_resume.py`, `dme/native_output_lock.py` | 本機輸出目錄檔案 | 對應模組原始碼 |

## 不變條件

- 任何上游模型回報 `truncated=true`、缺漏／多餘問題 ID 或非法機率值時，一律拒絕（fail-closed），不靜默降級或回傳部分結果。
- 同步單次請求上限 10,000 個實際 window × aspect 配對（非同步上限 1,000 篇／100,000 配對）；`whole` 模式單文上限 24,000 字元，`auto` 模式超過 24,000 字元自動切窗；`shadow` 證據受 `MAX_SHADOW_PAIRS` 限制。
- HTTP `.xlsx` 上傳串流上限 5 MiB，畸形 ZIP／XML 與非法控制字元統一回傳 HTTP `422`；未安裝 `openpyxl` 回傳 HTTP `501`。
- 原始未編譯要項（`raw_text`）不可混用 `background`/`scope` 或自訂面向，僅能為單一 `overall` 面向且需人工檢視。
- 單位分工由程式規則對應，不交由模型自行猜測（見 `specs/mvp.md`）。
- 續跑（resume）與異常回收只讀取唯讀來源並寫入新輸出目錄，且重用樣本與新實測吞吐量分開記帳。

## 錯誤、重試與回復邊界

- 失敗傳遞：API 驗證失敗回 `401`、預算／格式超限回 `422`、單機鎖或佇列滿回 `429`、找不到任務回 `404`、未完成結果回 `409`、上游後端失敗回 `502`。
- 重試責任：由呼叫端負責；API 本身不隱藏上游失敗或自動降級至其他模型。
- 中斷與回復：`dme/native_matrix.py` 採案例邊界合作式停止（Ctrl+C 取消待執行 future 並保留中斷 checkpoint）；`dme/jobs.py` 支援合作式取消；`dme/maritime_review_ui.py` 使用樂觀版號（optimistic revision）與原子替換（atomic replacement）避免覆寫衝突。

## 安全與信任邊界

- 身分與權限：`DME_API_KEY` 為啟動必填，所有 `/v1/*` 端點均以常數時間比對驗證 Bearer token；`maritime_review_ui` 限 loopback 並檢核同源 token。
- 敏感資料：禁止在程式、測試、設定範例或 `.ai/` 記錄真實憑證、私人內網位址或正式業務敏感資料。
- 外部輸入驗證：嚴格檢核上游 URL scheme／host（禁止攜帶帳密、query、fragment，禁用 HTTP redirect 與環境變數代理 `trust_env=False`）；遠端一般服務強制 HTTPS；合成基準用 RFC1918 HTTP 禁止攜帶 API key，且公開實拍 schema 禁止走內網明文 HTTP。
- 高風險操作：Clef 啟動前須固定 40 字元 revision SHA 並核對目錄 basename；禁止自動啟用外部／未審查端點清冊或執行正式部署。

## 效能與營運邊界

- 主要規模假設：`demo/scale_input.json` 覆蓋 44 docs × 100 aspects（4,400 pairs）；原生基準支援 Stress40 / Stress100 / Stress200。
- 可能的瓶頸：單進程 `Lock` 序列化同步請求；上游 GPU 記憶體、KV cache 與真實多卡負載均衡尚未完成完整實機驗證。
- 可觀測性：`GET /health`（僅程序存活，明確標示 `model_readiness: not_checked`）、`GET /v1/runtime`（進程內呼叫統計）、基準進度快照與選用 SSH GPU 採樣（預設關閉）。
- 已知部署限制：限本機 loopback PoC／受控基準研究；不具正式生產高可用或跨專案 GPU 隔離。

## 架構導覽

| 想修改的能力 | 優先查看 | 相關測試／契約 |
| --- | --- | --- |
| 核心匹配、後端契約、URL 安全與切窗 | `dme/core.py`, `dme/chunks.py`, `dme/batch_dispatch.py`, `dme/native_model_contract.py` | `tests/test_poc.py`, `tests/test_chunks.py`, `tests/test_batch_dispatch.py`, `tests/test_typed_backend.py` |
| HTTP API、要項編譯、非同步任務、Demo UI | `dme/api.py`, `dme/jobs.py`, `dme/web.py`, `dme/requirement_text.py`, `dme/service_budget.py` | `tests/test_jobs.py`, `tests/test_web.py`, `tests/test_raw_requirement.py`, `tests/test_requirement_text.py`, `tests/test_service_budget.py`, `tests/browser_demo.py` |
| 證據稽核、診斷與補救 | `dme/shadow_evidence.py`, `dme/shared_audit.py`, `dme/shared_grouped_audit.py`, `dme/evidence_*.py` | `tests/test_shadow_evidence.py`, `tests/test_shared_audit.py`, `tests/test_evidence_*.py` |
| H100 原生基準、續跑、鎖定與 ETA | `dme/native_matrix.py`, `dme/native_resume.py`, `dme/native_eta.py`, `dme/native_output_lock.py`, `dme/native_worker_status.py` | `tests/test_native_*.py`, `tests/test_benchmark_*.py` |
| D3 海事影像／文本與標註審閱 UI | `dme/d3_vision_benchmark.py`, `dme/d3_acceptance.py`, `dme/maritime_*.py`, `dme/vision_*.py` | `tests/test_d3_*.py`, `tests/test_maritime_*.py`, `tests/test_vision_statistics.py`, `tests/browser_maritime_review.py` |

## 維護規則

- 模組責任、資料流、依賴方向、信任邊界或不變條件改變時原地更新。
- 不在本檔保存「某日新增某檔」的工作紀錄；結果放 `memory.md`，原因與取捨放 `decisions.md`。
- 若現況與舊決策不同，先確認是實作偏離還是決策被取代，再同步兩者。
