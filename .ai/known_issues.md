# Known Issues

> 類型：Verified open problems。只保存已證實、尚未解決，而且可能影響後續開發或使用的問題。

## Open Issues

| ID | 嚴重度 | 問題 | 影響範圍 | Workaround | 證據 | 狀態 |
| --- | --- | --- | --- | --- | --- | --- |
| `KI-001` | High (P0) | Kev-9B 與 Clef-Flash 9B 尚未完成真實 H100 與中文業務語料完整評估（現有測試多為 CPU mock 與合成 PoC／Stress40） | 模型選型、門檻校準（初始 0.8 未校準）、真實吞吐與 VRAM 規劃 | 僅於報告標示為合成／mock 結果，不作正式品質宣稱 | `README.md`, `.ai/decisions.md`, `docs/operator-stress40-baseline.md` | Open |
| `KI-002` | Medium | DME API 尚無 TLS、多租戶隔離、重啟可恢復非同步佇列或跨進程／跨專案 GPU 準入上限 | 服務安全性與多使用者操作 | 限本機 loopback 使用，禁止直接對外暴露或接觸正式敏感資料 | `README.md`, `dme/api.py`, `dme/jobs.py` | Open |
| `KI-003` | Medium | D3 Maritime Pilot40 僅為 40 張低解析度合成影像與單一助理暫定標註；SeaDronesSee ODv2 官方／HF 來源於容器內因 DNS 阻擋無法直接下載 | 海事視覺模型外部效度與負樣本評估 | 維持探索性基線標示，待獨立高解析度虛構／實拍影像與雙人獨立標註審查 | `.ai/backlog.md`, `docs/research/d3-maritime-pilot40/` | Open |
| `KI-004` | Low | 歷史設計原件（`text_category_profiler_Decision_Model_技術討論文件.docx`、`text_category_profiler_decision_model_agent_handoff.md`）尚未移轉至本 repo；Pilot40 原始 DOCX 二進位檔未直接存放於 repo | 早期設計背景與原始 Word 檔直接檢視 | Pilot40 DOCX 可由已歸檔重建來源重現（已記 SHA-256）；歷史背景參考 `specs/mvp.md` 與 `.ai/decisions.md` | `specs/mvp.md`, `.ai/decisions.md`, `.ai/memory.md` | Open |
| `KI-005` | Medium | Windows／H100 實機之異常中斷寫入鎖、斷電 fsync 持久性與跨計畫實測 ETA 誤差尚未完成實機驗收 | 長時間基準續跑與時間預估準確度 | 依賴 Linux 單元／子程序鎖測試與保守預設；續跑採唯讀來源＋新輸出目錄 | `.ai/backlog.md`, `.ai/archive/memory-2026-12-early.md` | Open |

## Issue Details

### `KI-001` — 真實 H100 與業務語料模型驗收未完成
- 首次確認日期與環境：2026-12-08（PoC 初始化與後續合成基準測試）。
- 證據位置：`README.md`、`.ai/decisions.md`、`docs/operator-stress40-baseline.md`、`docs/h100-native-matrix.md`。
- 預期與實際行為：預期以同硬體、同資料、同精度對 Kev-9B 與 Clef-Flash 9B 完成實機品質／延遲／VRAM 比較並校準門檻；實際僅有局部操作員合成探測與 Stress40 基線，尚缺獨立業務語料與完整雙卡受控實測。
- 影響與範圍：阻擋模型正式選型、自動自適應策略啟用與生產門檻設定。
- 修復條件：於授權 H100 環境完成完整受控實測並記錄精確模型 digest、硬體、冷熱快取與重複次數（相關工項 `DME-006`, `DME-014`）。
- 狀態：`Open`。

### `KI-002` — API 僅限本機 PoC，缺乏正式安全與持久化佇列
- 首次確認日期與環境：2026-12-08（`dme/api.py`, `dme/jobs.py`）。
- 證據位置：`README.md`、`dme/api.py`、`dme/jobs.py`。
- 影響與範圍：無法直接公開暴露服務或支援多租戶／跨重啟長任務；單一進程 `Lock` 序列化同步推論。
- Workaround：僅綁定 `127.0.0.1`，並嚴格要求 `DME_API_KEY`。
- 修復條件：依未來正式化需求另行授權設計（相關工項 `DME-005`, `DME-012`, `DME-013`）。
- 狀態：`Open`。

### `KI-003` — D3 海事視覺外部效度與公開資料集取得受限
- 首次確認日期與環境：2026-12-10～2026-12-11（PR #77–#82）。
- 證據位置：`.ai/backlog.md`、`.ai/memory.md`、`docs/research/d3-maritime-pilot40/`。
- 預期與實際行為：SeaDronesSee ODv2 原始檔於容器內因 DNS 無法連線；Pilot40 為 40 張低解析度合成影像與暫定單人標註，不代表真實世界泛化能力。
- 修復條件：建立獨立高解析度場景、獨立驗證切分與兩位獨立標註者盲審，或於具網路權限環境完成合法授權公開資料集匯入與負樣本標註。
- 狀態：`Open`。

### `KI-004` — 歷史設計原件與 Pilot40 原始 DOCX 二進位檔待移轉
- 首次確認日期與環境：2026-12-08（`specs/mvp.md`）與 2026-12-11（PR #82）。
- 證據位置：`specs/mvp.md`、`.ai/decisions.md`、`.ai/memory.md`。
- Workaround：保留文字摘要與可重現重建來源（Pilot40 DOCX SHA-256 `19f72a9bc1597ef5bea7ca4bd6d5afb9e8265153d92c0fba53e2626b8db26c3c`）。
- 狀態：`Open`。

### `KI-005` — Windows／H100 續跑寫入鎖與 ETA 實機驗收未完成
- 首次確認日期與環境：2026-12-10（PR #68–#70）。
- 證據位置：`.ai/backlog.md`、`.ai/archive/memory-2026-12-early.md`。
- 預期與實際行為：目前僅於 Linux 執行子程序鎖／中斷單元測試，尚未於 Windows 與 H100 實機驗證異常中斷回收、fsync 斷電持久性與真實 ETA 預測誤差。
- 狀態：`Open`。

## Recently Resolved

| ID | 解決摘要 | 驗證 | 日期 | 相關變更／決策 |
| --- | --- | --- | --- | --- |
| — | 暫行 `.ai/` 缺乏跨平台入口與 AARM 完整協定（已於 PR #85 完成 AARM v1.0.0 導入並併入 `main` `a0ec4672`） | 靜態 40/40 檔案與保全核對；Hosted CPU `49080797088`/`49080770790`、Browser E2E `49080797039`/`49080770813` 全綠；官方 Codex Review CLEAN | 2026-12-13 | PR #85, `DME-001`, `ADR-0005` |

## 記錄準則

適合記錄：可重現產品 bug、資料限制、持續影響驗證的環境／工具限制、已確認的外部服務限制。
不適合記錄：單次網路抖動、打錯命令、尚未重現的猜測或純改善願望。

## 維護規則

- 解決後保留近期摘要與驗證，不讓同一問題被重複診斷。
- Recently Resolved 超過約 20 筆時，將較舊條目移到 `.ai/archive/known-issues-YYYY.md` 並更新索引。
- Workaround 不得掩蓋真實失敗或降低安全邊界而未說明風險。
