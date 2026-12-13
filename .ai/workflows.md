# Development Workflows

> 類型：Current state。保存可重現的安裝、執行與驗證方式。AI 代理人不得執行尚未查證的占位命令。

## 環境前提

| 項目 | 要求 | 查證來源 |
| --- | --- | --- |
| 作業系統 | Linux（Hosted CI `ubuntu-latest`）；操作員亦於 Windows 遠端執行 H100 基準 CLI | `.github/workflows/ci.yml`, `docs/h100-windows-remote-benchmark.md` |
| Runtime 版本 | Python `>=3.10`（Hosted CI 使用 Python `3.11`） | `pyproject.toml`, `.github/workflows/ci.yml` |
| 套件管理器 | `pip`（PEP 517 `setuptools>=68`） | `pyproject.toml`, `.github/workflows/ci.yml` |
| 必要本機服務 | CPU 契約測試不需外部服務；瀏覽器 E2E 需 Playwright Chromium（使用本機 loopback test double）；實機 API／基準測試需本機或受控上游 Kev／Clef／Ollama 服務 | `README.md`, `.github/workflows/browser-e2e.yml` |
| 必要環境變數 | 僅列名稱與用途（不列值）：`DME_API_KEY`（API Bearer key，啟動必填）、`DME_BACKEND`（`kev` 或 `clef`，預設 `kev`）、`DME_CONFIG`（選用 YAML model profiles 路徑）、`KEV_URL`/`KEV_API_KEY`/`KEV_MODEL`、`CLEF_URL`/`CLEF_API_KEY`/`CLEF_MODEL`、`CLEF_MODEL_PATH`/`CLEF_MODEL_REVISION`（啟動 `dme/clef_server.py` 必填，revision 須為 40 字元 SHA 且目錄 basename 相符） | `dme/api.py`, `dme/core.py`, `dme/clef_server.py`, `README.md` |

## Canonical Commands

以下均取自 `pyproject.toml`、`README.md` 與 `.github/workflows/{ci.yml,browser-e2e.yml}`；未配置工具標示「未配置」。

| 用途 | 命令 | 工作目錄 | 狀態／最後查證 |
| --- | --- | --- | --- |
| 安裝測試依賴 | `python -m pip install -e '.[test]'` | repository root | Verified from `ci.yml` & `README.md`（本次純文件初始化未安裝依賴） |
| 安裝 Vision 依賴 | `python -m pip install -e '.[vision]'` | repository root | Verified from `pyproject.toml` & `README.md`（未於本環境執行） |
| 安裝 Excel 依賴 | `python -m pip install -e '.[excel]'` | repository root | Verified from `pyproject.toml`（未於本環境執行） |
| 啟動 DME API（開發／PoC） | `uvicorn dme.api:app --host 127.0.0.1 --port 9012`（需設定 `DME_API_KEY`） | repository root | Verified from `README.md` & `dme/api.py` |
| 啟動上游 Kev／Clef 模型 | `bash scripts/launch_kev.sh` / `bash scripts/launch_clef.sh`（須先依 `docs/h100-runbook.md` 審查並固定版本） | repository root | Verified from `README.md` & `scripts/`（未於本環境執行） |
| Build | 未配置（純 Python editable package） | repository root | N/A |
| Format | 未配置 | repository root | N/A |
| Lint | 未配置 | repository root | N/A |
| Type check | 未配置 | repository root | N/A |
| 最小 smoke test | `python -m pytest -q tests/test_poc.py`（或針對修改模組之 `tests/test_<module>.py`） | repository root | Verified from `tests/`（已於本機虛擬環境與 Hosted CI 驗證） |
| 完整 CPU 契約測試 | `python -m pytest -q` | repository root | Verified on `1c29515d`（538 passed, 1 warning）與 Hosted CI Python 3.11 |
| 瀏覽器 Demo E2E | `python tests/browser_demo.py` 與 `python tests/browser_maritime_review.py`（需先安裝 `playwright>=1.49,<2` 與 Chromium） | repository root | Verified in Hosted CI `browser-e2e.yml`（loopback mock） |
| H100／D3 基準 CLI | 見 `README.md`、`docs/h100-runbook.md`、`docs/h100-native-matrix.md`、`docs/d3-maritime-vision-benchmark.md` | repository root | Documented（僅於授權 GPU／Ollama 操作環境執行） |

## 專案專屬交付與合併閘門（嚴格規則，優先於一般備援）

源自 `.ai/decisions.md`（`ADR-0002`, `ADR-0006`）與 `.ai/DELIVERY.md`，本專案採較嚴格規則：

- 每輪自主開發上限 **10 PR**，僅限已驗證之 repository 變更。
- **合併必要條件（缺一不可）**：
  1. 確認精確當前 PR HEAD SHA。
  2. Hosted CI（`CPU contract tests` + `Browser demonstration E2E`）於該精確 HEAD 全數成功且必要測試通過。
  3. 該精確 HEAD 的 **官方 Codex Code Review** 完成且無未解決之 finding 或 review thread（不擅自以自我審查或舊 HEAD 結果替代）。
  4. 可合併、無衝突改動，並以 `expected HEAD SHA` 合併。
- 禁止繞過閘門、禁止捏造測試結果、禁止將 CPU mock 或合成 test double 宣稱為真實模型／GPU 推論結果；未完整驗證則保持 PR 為 OPEN。
- **知識更新與 Checkpoint 節奏（`ADR-0006`）**：後續優先將必要的 `.ai/` 知識更新與 Checkpoint 納入既有功能 PR，避免無實質必要的獨立文件 PR；但重要里程碑、中斷及上下文壓縮前仍須保留必要持久化保存機制。本地 `NORMAL` Framework Log（`.ai/logs/framework/`）由 `.git/info/exclude` 排除，不得提交 Git。

## 驗證矩陣

| 變更類型 | 最小必要檢查 | 需要擴大驗證的條件 |
| --- | --- | --- |
| 純文件／`.ai/` 維護 | 連結、路徑、命令、格式一致性、敏感資訊掃描與完整 `git diff` 檢視 | 文件涉及可執行命令、CI 或 API／CLI 契約 |
| 小型單模組邏輯（`dme/*.py`） | 對應 `tests/test_<module>.py` 定向 pytest | 影響 `dme/core.py`、`dme/api.py`、共用契約或續跑簽章時執行完整 `python -m pytest -q` |
| API／CLI／schema／設定格式 | 契約測試 + 完整 `python -m pytest -q` + 錯誤／邊界相容性檢查 | 影響 `/demo` 或審閱 UI 時加跑瀏覽器 E2E |
| UI（`dme/web.py`, `dme/maritime_review_ui.py`, `dme/maritime_review_page.py`） | 對應單元測試 + `tests/browser_demo.py` 與 `tests/browser_maritime_review.py` | 任何路由、權杖／同源檢查或互動流程變更 |
| 基準／續跑／鎖定邏輯 | 單元測試 + 失敗／鎖定／中斷回歸測試；Hosted CI 全套通過 | 實機準確率、VRAM 或吞吐量宣稱一律需真實授權 GPU 執行證據 |

## 測試資料與外部服務

- 最小 fixture：`demo/input.json`、`demo/gold.json`、`demo/input_en_questions.json`、`demo/scale_input.json`、`demo/requirements_long.txt`。
- 測試是否允許網路：單元測試與瀏覽器 E2E 均使用 loopback mock／`tests/demo_fixture_server.py`，不應依賴外網（容器環境亦曾出現官方／HF 網域 DNS 失敗）。
- 外部服務替代方式：單元與瀏覽器測試使用 `httpx` transport mock 或本機 loopback test double，所有報告必須明示為 mock／合成測試，不得冒充真實模型推論。
- 測試產物位置與清理方式：本機基準輸出依 `.gitignore` 放於 `benchmark-results*.json` 或 `benchmark/d3-*/`；勿將未經明確歸檔的臨時測試輸出提交至 Git。

## 常見失敗與替代驗證

| 限制 | 首選驗證 | 安全替代 | 不足之處 |
| --- | --- | --- | --- |
| 遠端／開發容器無 GPU 或無本機 Kev／Clef／Ollama 服務 | 授權 H100／RTX 操作員環境實機執行並記錄模型 digest、硬體與重複次數 | CPU 契約測試（`pytest`）+ loopback mock + Hosted CI | 無法驗證真實模型品質、中文準確率、GPU 駐留、VRAM 峰值或實機吞吐量 |
| 目前容器缺少 `pytest`／`httpx`／`PyYAML`（且純文件任務禁止安裝依賴） | Hosted CI（`ci.yml` + `browser-e2e.yml`） | 靜態路徑、連結、格式、敏感資訊與 diff 核對 | 無法於本地實測 Python 單元測試，須於 PR 觸發 Hosted CI 並如實標記未本地執行 |
| 容器無外網存取公開資料集（如 SeaDronesSee ODv2 DNS 失敗） | 操作員離線下載並附來源校驗與授權聲明匯入 | 合成／虛構小規模 fixture 契約驗證 | 不具外部實拍影像泛化效度 |

## 完成前檢查

- 確認使用此 repo 已查證的 runtime 與套件管理方式；純文件／框架維護不修改產品程式與依賴。
- 先跑最相關檢查，再依風險擴大；不把正式部署、外部傳輸、模型訓練或無核准合併當成一般測試。
- 所有未執行、被阻擋或來自歷史回報的檢查均在最終回報中明確區分。

## 維護規則

- 命令變更時原地更新表格，附上可查證來源與最後驗證時間。
- 臨時 debug 命令、完整 log 與一次性 workaround 不留在本檔。
- 長期限制記在 `known_issues.md`；有長期取捨的流程改變記在 `decisions.md`。
