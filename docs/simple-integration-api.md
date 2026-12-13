# DME 對外極簡整合 API 指南（`/v1/screen` & 擴充 `/v1/matches` / `/v1/jobs`）

本文件說明如何讓其他子系統以最少欄位快速串接 DME，同時支援**長文本自動切窗**與**大批次非同步任務（先送件再查進度）**。

> 注意：DME 目前為本機／受控內網 PoC 服務（預設 loopback，無 TLS 或多租戶隔離），所有 `/v1/*` 端點均須攜帶 `Authorization: Bearer $DME_API_KEY`。

## 1. 最簡同步端點：`POST /v1/screen`

只需提供 4 個核心必填欄位：`documents[].id`、`documents[].text`、`requirements[].id`、`requirements[].text`。預設 `document_mode: "auto"`（單篇 ≤ 24,000 字整篇判定；> 24,000 字自動重疊切窗並附候選證據區段）。

```bash
curl -X POST http://127.0.0.1:9012/v1/screen \
  -H "Authorization: Bearer $DME_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "documents": [
      {"id": "DOC-001", "text": "文件內容..."}
    ],
    "requirements": [
      {"id": "REQ-001", "text": "比對要項內容...", "reference_date": "2026-12-13"}
    ]
  }'
```

### 回應範例（扁平 `matches` 列表）

```json
{
  "backend": "kev-systemone",
  "document_mode": "auto",
  "question_language": "zh",
  "threshold": 0.8,
  "pairs": 1,
  "requests": 1,
  "evaluated_window_pairs": 1,
  "elapsed_seconds": 0.12,
  "matches": [
    {
      "document_id": "DOC-001",
      "requirement_id": "REQ-001",
      "score": 0.95,
      "status": "relevant",
      "chunked": false,
      "window_count": 1,
      "reference_date": "2026-12-13",
      "evidence_candidates": []
    }
  ]
}
```

- 同步上限：最多 `100` 篇文件、單篇最長 `120,000` 字元、合計最多 `10,000` 組實際 `window × requirement` 配對。
- 未知欄位直接回 `422`（`extra="forbid"`），避免欄位打錯字卻靜默忽略。

## 2. 大批次非同步端點：`POST /v1/screen/jobs`

適合超過 100 篇或包含多篇長文的大批次送件（上限 **`1,000` 篇文件**、合計 **`100,000` 組實際 `window × requirement` 配對**，單篇上限 `10,000` 配對）。

```bash
# 1) 送件（回傳 202 與 job_id）
curl -X POST http://127.0.0.1:9012/v1/screen/jobs \
  -H "Authorization: Bearer $DME_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"documents":[...],"requirements":[...]}'

# 2) 查單筆進度（含 processed_documents / total_documents / progress_percent）
curl -H "Authorization: Bearer $DME_API_KEY" \
  http://127.0.0.1:9012/v1/screen/jobs/<job_id>

# 2b) 列出目前記憶體內之 screen 任務（依建立順序由新到舊）
curl -H "Authorization: Bearer $DME_API_KEY" \
  http://127.0.0.1:9012/v1/screen/jobs

# 3) 完成後取扁平 matches 結果（未完成回 409；亦可改取 /result.xlsx 下載 Excel）
curl -H "Authorization: Bearer $DME_API_KEY" \
  http://127.0.0.1:9012/v1/screen/jobs/<job_id>/result

# 4) 必要時合作式取消（202）
curl -X POST -H "Authorization: Bearer $DME_API_KEY" \
  http://127.0.0.1:9012/v1/screen/jobs/<job_id>/cancel
```

## 2b. 單篇便利端點：`POST /v1/screen/one`

若呼叫端每次只送單篇文件對多條要項，可直接使用扁平欄位 `document_id` + `document_text`（無須外層 `documents[]` 陣列，其餘驗證、長文自動切窗與扁平 `matches` 回應與 `/v1/screen` 完全一致）：

```bash
curl -X POST http://127.0.0.1:9012/v1/screen/one \
  -H "Authorization: Bearer $DME_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "DOC-001",
    "document_text": "單篇文件內容...",
    "requirements": [
      {"id": "REQ-001", "text": "比對要項內容..."}
    ]
  }'
```

## 3. 完整端點同步升級：`POST /v1/matches` 與 `POST /v1/jobs`

既有的完整端點現在也向後相容支援：
- `requirements[]` 可直接傳極簡 `{"id": "REQ-001", "text": "比對要項內容..."}`（自動對應 `raw_direct` 路徑，不自動推定單位分工），亦可與原本的結構化 `aspects` 要項混用。
- `document_mode` 新增 `"auto"`（維持預設 `"whole"` 以保持既有相容性）。
- `POST /v1/jobs` 同步放寬至受控大批次上限（`1,000` 篇文件／`100,000` 實際 `window × aspect` 配對），新增 `GET /v1/jobs` 列出進行中與近期任務、`GET /v1/jobs/{job_id}/result.csv` 匯出零相依 CSV、以及 `GET /v1/jobs/{job_id}/result.xlsx` 匯出 Excel；與 `/v1/screen/jobs`（亦支援 `/result.csv` 與 `/result.xlsx`）共用單一進程內佇列與鎖、但依 `result_format` 隔離查詢路徑。

## 限制
- 非同步任務佇列仍為進程內記憶體（重啟服務即清除），最多保留有限的進行中與已完成任務（見 `dme/jobs.py`）。
- 取消為合作式，會等待目前批次模型呼叫完成後停止並捨棄部分結果。
- 門檻預設 `0.8` 尚未經真實業務語料校準。

## Reattaching from the demonstration UI

After reopening `/demo`, enter the API key again, select the original API mode, and use **更新任務列表** then **接續查看任務**. The UI polls the selected existing job, without submitting a replacement. Cancellation and JSON/CSV/XLSX downloads use that job's original endpoint family. The original submitted documents and requirement titles are not restored: the UI shows returned IDs and available evidence only. The list is a process-local, bounded retention view shared by callers holding the service API key, not a personal history or durable queue. Jobs may expire or disappear on service restart. The key and selection are not persisted in browser storage; changing the key or API mode invalidates the selection. No automatic replay or retry.

## 非同步任務耗時觀測

任務送件、狀態、列表及取消回應共用 additive 欄位 `queue_seconds`、`execution_seconds`、`age_seconds`（秒，使用程序內 monotonic clock，四捨五入至毫秒）。排隊包括等待 worker 與 backend lock；執行時間自取得 lock 並標記 running 起，包含比對、彙整與格式化，而非 GPU 純推論時間。尚未開始的任務 execution_seconds 為 null；終態固定在完成／失敗／取消時，不包含結果保留時間。/demo 顯示同一份觀測值。欄位可能因四捨五入有微小差異；不推估 ETA、不儲存歷史、不變更佇列策略。舊客戶端可忽略新增欄位。

## 非同步工作量觀測

共用任務快照新增 `total_window_pairs`（依原始切窗規則計算的基礎 window×aspect 配對數）、`completed_window_pairs`（已完整處理並接收之文件群組的基礎配對）、`window_pair_progress_percent` 與 `window_pairs_per_second`（累計完成配對／自 running 起的實際牆鐘秒數，非瞬時速率；未滿一秒或尚無完成工作時為 null）。終態固定，取消／失敗不計未接收的部分群組。此計數不含 shadow evidence、recovery 額外題目，不代表 token 數、GPU 時間或等成本工作，不能直接當 ETA。原有文件進度維持不變；兩種 API 格式共用計數定義。

## CSV 結果匯出（零外部依賴）

`GET /v1/jobs/{job_id}/result.csv` 與 `GET /v1/screen/jobs/{job_id}/result.csv` 不需安裝 `openpyxl`，回傳 UTF-8 BOM（相容 Windows Excel 繁體中文）、RFC 4180 CRLF 格式與 `Cache-Control: no-store`，欄位為 `document_id,requirement_id,aspect_id,score,status,units,evidence_count,evidence_excerpts`。所有文字欄位皆會針對公式前綴（`=`, `+`, `-`, `@`, `\t`, `\r`，含前導空白後）加上單引號防護；當結果含 XML 非法控制字元或超過 Excel 32,767 字元儲存格上限時，可作為 `.xlsx` 之外的無損替代匯出格式。
