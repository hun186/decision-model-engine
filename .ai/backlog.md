# DME Backlog

> 類型：Active work queue。保留所有穩定工項 ID（`DME-001`–`DME-016`）、驗收證據與尚未完成事項；2026-12-08 至 2026-12-11 之 PR #1–#84 歷史階段性進度段落已原樣歸檔至 `.ai/archive/backlog-2026-12-early.md`。

## 固定範圍與原則
- 正式生產資料、模型訓練、正式環境部署與外部教師模型傳輸均維持範圍外（見 `ADR-0003`）。
- 條件式自主資料集工廠維持 P2，無實測需求不進行訓練。
- 每輪自主開發上限 10 PR，嚴格維持精確 HEAD Hosted CI + 官方 Codex Code Review + `expected HEAD SHA` 合併閘門（見 `ADR-0002`）；不得將合成 test double 誤認為真實模型推論。

## Active / Open Backlog（尚未完成或待實機驗收）

| ID | 優先級 | 狀態 | 目前基礎／已併入證據 | 尚未完成事項／驗收閘門 |
| --- | --- | --- | --- | --- |
| `DME-006` | P0 | Partial / Open | 啟動預檢、單機與配對基準（PR #13/#14）、循序 Kev/Clef 9B 文字套件（PR #84 `e0b6409e`，535 CPU PASS） | 真實 H100 完整 DME E2E、中英文與批次吞吐實機比較（含模型 digest、硬體、冷熱快取、重複計時）；Windows 實機驗收待執行 |
| `DME-007` | P0 | Open | 僅合成 gold（`demo/gold.json`、Stress40） | 真實業務品質稽核待核准；不進行人工語料大規模蒐集 |
| `DME-014` | P0 | Partial / Open | 請求內文件排程與雙軸基準（PR #17/#22）、原生矩陣／雙卡／續跑／鎖定／ETA（PR #56–#70） | 真實 H100 吞吐、VRAM 峰值、含排隊 P95、雙卡加速驗證、Windows 鎖定／斷電 fsync 與實測 ETA 誤差（`KI-001`, `KI-005`） |
| `DME-002` | P1 | Partial / Open | 雙 SystemOne adapter 已併入；操作員曾回報 Kev BF16 Ollama API smoke（歷史紀錄） | 真實 GPU 駐留、Clef-Flash 9B BF16 實機與完整模型契約驗證待完成 |
| `DME-003` | P1 | Partial / Open | 640 與 4,400 配對合成 fixture 已併入（`demo/input.json`, `demo/scale_input.json`） | 真實業務標註未驗證 |
| `DME-004` | P1 | Partial / Open | 多面向匹配 CPU 契約與 `document_mode="auto"` 全消費者統一已併入（PR #86 `0a000a67`） | 真實模型品質與預設 `0.8` 門檻校準待完成 |
| `DME-005` | P1 | Partial / Open | 同步 `/v1/matches`、極簡 `/v1/screen*`（PR #86/#90）、受限非同步 `/v1/jobs*` 與列表端點已併入 | 持久化任務佇列、多租戶隔離與正式 TLS 仍待另行授權設計（`KI-002`） |
| `DME-008` | P1 | Partial / Open | 整合 `/demo` UI、`auto` 切窗與 `/v1/screen/jobs` 模式（PR #12/#88 `eed6e12b`）、瀏覽器 E2E PASS（test double） | 真實模型接線之 demo 展示待驗收 |
| `DME-009` | P1 | Partial / Open | 顯式章節編譯器（PR #8）與 raw-direct 整體相關性（PR #16）已併入 | 非受限語意編譯器與經審查之教師 LLM 整合仍待規劃（禁止未授權外部傳輸） |
| `DME-010` | P1 | Partial / Open | 字元切窗、`auto` 切窗、可選證據稽核／分組／共用／補救（PR #9/#19/#21/#28–#37/#86）已併入 | 經校準之語意證據、token-aware 自適應切分與真實語料診斷重跑待驗證 |
| `DME-012` | P1 | Partial / Open | 進程內受限非同步任務、進度、合作式取消與列表查詢（PR #11/#86/#90）與 Web 既有任務接續（PR #92）已併入 | 排隊／執行／總耗時觀測 PR #95、基礎切窗配對與累計速率 PR #96 已合併；候選：目前任務基礎配對粗估剩餘時間（`feat/job-remaining-estimate`），待 CI/Review，真實模型 ETA 誤差尚未驗證。重啟可恢復持久化與多使用者隔離待另行授權（`KI-002`） |
| `DME-013` | P1 | Partial / Open | YAML 模型設定檔、離線 GLM 清冊、服務執行預算、端點池、身分預檢與觀測（PR #20/#23/#24/#26/#27）已併入 | 跨進程／跨專案 GPU 準入控管、自適應派送與內網 HTTP 安全審查仍待完成 |
| `DME-015` | P1 | Partial / Open | 共用切窗批次、離線校準、結構建議與生成研究基線 B–E（PR #32–#55，research-only）已併入 | 經獨立驗收的自適應級聯策略；未校準低分禁止自動永久拒絕或自動啟用 |
| `DME-016` | P2 | Partial / Open | 根路徑 `/demo` 導向與 `/health`、`/v1/runtime` 已實作；候選 PR 新增 `scripts/launch_dme_conda.sh`（Linux/WSL，含 `test_launch_scripts.py` 20 項測試）與 `scripts/launch_dme_conda.bat`（強制 loopback 與 `DME_API_KEY`，不放寬遠端 HTTP 策略） | Windows `.bat` 實機執行待 Windows 操作員驗收 |
| `DME-001` | P2 | Partial / Open | 官方 AARM v1.0.0（PR #85 `a0ec4672`）已完成導入並清理全部已合併／被取代歷史遠端分支 | 歷史設計原件（`text_category_profiler_*`）與 Pilot40 原始 DOCX 二進位檔去向待確認（`KI-004`） |
| `D3-Pilot-Next` | P1 (Research) | Open | D3 靜態海事影像基準、單人標註 UI、trusted LAN 與 Pilot40 探索性基線歸檔（PR #70–#83） | 獨立高解析度虛構／合法實拍場景、獨立切分與雙人獨立盲審；真實 GPU 遙測與並發仍屬獨立研究閘門（`KI-003`） |

## Completed Foundations（已完成且無阻塞遺留之核心工項）

| ID | 完成摘要 | 驗收證據 | 備註／剩餘邊界 |
| --- | --- | --- | --- |
| `DME-011` | 本機 Excel CLI（PR #10）與 HTTP `.xlsx` 匯入／範本／結果匯出 API 及 `/demo` UI 整合（PR #89 `467edddb`） | Hosted CPU `49091126186`/`49091121271`、Browser E2E `49091126197`/`49091121264` PASS、Codex Review CLEAN（修復 3 項 P2） | CPU mock 與 loopback E2E 驗證；大型正式試算表與實機模型壓測待補 |
| `PR #86/#90` | 對外極簡 4 欄位 `/v1/screen`、`/v1/screen/one`、`/v1/screen/jobs*`、`GET /v1/jobs`、`Requirement {id, text}` 簡寫與大批次非同步上限 | PR #86 (`0a000a67`), PR #90 (`1c29515d`)；Hosted CI + Codex Review CLEAN；`main` 本機 `pytest -q` 538 passed | 進程內佇列與實機門檻校準仍受 `DME-004`/`DME-005`/`DME-012` 追蹤 |

## Archive Index
- 2026-12-08 至 2026-12-11（PR #1–#84）之完整歷史階段性 backlog 紀錄已原樣保全移至 `.ai/archive/backlog-2026-12-early.md`（索引見 `.ai/archive/README.md`）。

## Cross-agent claim fields
For each active item record owner/session identifier (non-sensitive), repository, base SHA, branch, PR link, last checked UTC, acceptance and evidence reference. Claim is advisory, not atomic; coordinate overlapping work using `.ai/COLLABORATION.md`. Recheck remote state before assigning or updating; keep stable IDs (`DME-*` / `BL-*`) and reconcile conflicting changes. Done requires actual acceptance evidence.
