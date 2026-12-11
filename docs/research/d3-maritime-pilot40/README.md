# D3 海事影像多項決策：H100 Pilot40 實測研究紀錄

2026-12-11｜探索性研究｜使用者提供 h100-d3-pilot40.zip；與 D3_Maritime_Pilot40 資料集 manifest SHA-256 `bd8c02f10bf1679c9a242e947169e160d6567cd74f83239dce7c95cef20c1c9e` 相符。四組 request log SHA-256、所有 40 張原圖雜湊、CSV gold 與 manifest 核對一致。40 張 AI 合成寫實圖片不是實景測試，標註為單一助手初步核對。

## 實測摘要

Windows → H100 區網 Ollama 0.40.21；四模型 Q8_0，160/160 請求、1280/1280 決策分數，4/4 digest 前後一致。每圖八題，閾值 0.5；每模型 284 個有效標籤（73 正、211 負），36 U 不計分。GPU monitoring none：無 GPU residency、利用率、VRAM 或負載平衡歸屬證據。

| Model | Accuracy | Precision | Recall | Micro F1 | Macro F1 | FP | FN | Wall s | P50 ms | P95 ms | Decisions/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2B | 97.18% | 100% | 89.04% | 94.20% | 90.77% | 0 | 8 | 8.67 | 216 | 223 | 36.91 |
| 4B | 97.89% | 95.89% | 95.89% | 95.89% | 95.72% | 3 | 3 | 17.26 | 319 | 328 | 18.54 |
| 9B | 98.24% | 95.95% | 97.26% | 96.60% | 95.80% | 3 | 2 | 20.20 | 433 | 459 | 15.84 |
| 27B | 97.18% | 94.52% | 94.52% | 94.52% | 94.82% | 4 | 4 | 49.03 | 1064 | 1099 | 6.53 |

2B／4B／9B 是本次 F1－速度 Pareto 前緣；9B 與 2B 僅差三個有效判斷，配對 bootstrap 區間跨零，不能外推。2B 將 threshold 降至 0.1 可使 recall=98.63%、FP=6、FN=1、F1=95.36%，僅為同集探索。P018/P027 的船與附著救生圈在四模型均漏判複合目標，P019/P020 救生筏與船舶定義待複查；P040 風浪主觀標準待核對。下一階段：120 張獨立場景、原生高解析度、雙人標註複查、題數及併發效率、2B+9B 級聯獨立測試。

## 資料集與全部圖片

[data/D3_Maritime_Pilot40](../../../data/D3_Maritime_Pilot40)：八組各 5 張，P001–P040；32 張來自兩批 4×4 接觸表，8 張為資訊圖無文字照片區域；137×112 至 356×266，無放大或衍生圖灌水。原始圖片、provenance.json、核心 8 題 manifest、labels-core8.csv、support.json 均在原資料集。Word 附錄 A1–A8 包含全部 40 張、解析度、標註及生成家族。

## 完整 Word 報告的復現

原始 PNG 版 Word 已交付使用者，18 頁、4,969,694 bytes。直接二進位上傳因連線傳輸失敗，尚未入庫；本目錄包含凍結的報告組裝資料及離線復現腳本，無須重新測試或下載依賴。由專案根目錄執行：

```cmd
python docs/research/d3-maritime-pilot40/rebuild_pilot40_report.py --out docs/research/d3-maritime-pilot40/D3_Maritime_Pilot40_H100_Research_Report_20261211.docx
```

產出應與使用者收到的原始 Word 位元組一致，SHA-256：

`19f72a9bc1597ef5bea7ca4bd6d5afb9e8265153d92c0fba53e2626b8db26c3c`

Git blob SHA-1：`43c85efb5b61e3ed39b6a5a58659490edaa1af12`。復現腳本會檢查每張圖與報告雜湊、不覆寫既存輸出。另一 1,211,663 bytes JPEG 輕量 Word 已交付使用者（相同內容、原始像素尺寸但重編碼），未宣稱入庫。報告為實測研究紀錄，不是正式部署、實景品質或硬體效能驗收。
