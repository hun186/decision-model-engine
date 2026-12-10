# D3 海事靜態影像決策 Benchmark

此為獨立的 DME CLI 測試模組，不修改文字 /v1/matches API 或模型派工策略。預設本機 Ollama 127.0.0.1:11434，Ollama >=0.40.9，先由操作者安裝模型。不得發送至雲端、非 loopback 或自動下載模型。

首次更新後，如要自動生成圖片，安裝選配依賴：

    python -m pip install -e ".[vision]"

一行啟動完整 320 圖、16 問題/圖（5120 個決策輸出/模型）：

    python -m dme.d3_vision_benchmark --model d3:2b-q8_0

兩個模型依序比較（不是同時載入）：

    python -m dme.d3_vision_benchmark --model d3:2b-q8_0 --model d3:4b-q8_0

小規模功能檢查：

    python -m dme.d3_vision_benchmark --model d3:2b-q8_0 --per-scenario 1 --limit 4 --out benchmark/d3-smoke

只生成 400 張圖片及 gold，離線檢查，不連線：

    python -m dme.d3_vision_benchmark --dataset-only --per-scenario 20 --out benchmark/d3-dataset400

原始 AI 照片風格 pilot zip 解壓後可直接匯入，不必重新下載或複製到公開 repo：

    python -m dme.d3_vision_benchmark --dataset path/to/d3_maritime_benchmark --model d3:2b-q8_0 --variant all

每張圖片以 images: [base64] 傳遞一次，questions 同時含 16 個獨立 noul 判斷，不拆 batch、不自動重試。這些分數不要求加總為 1；不得當作真實救援機率。保留 raw response、逐圖逐題 score、gold、threshold、各題正負樣本數、缺漏、F1、召回、Brier、per-scenario/per-variant、P50/P95、wall throughput、GPU 採樣及前後 tag digest。初次載入也計時；比較時注意快取及外部負載。中斷可保存已返回的 JSONL；不提供本模組自動續跑。使用新輸出目錄；不要提交 benchmark 產物。

預設 20 種情境 × 16 組固定種子變化，獨立的場景配置而非一張圖的縮放副本：空海、軍艦外觀、漁船、貨船、帆船、救援艇、游泳者、疑似求救、貨櫃、漂流木、浮標、油膜外觀、重煙、雙船、霧中不明船影、白浪、空救生圈、漁船救生圈、貨船加漂流木、救援艇加落水求救。畫面是程序生成的圖像插畫，並非真實照片；同樣式模板存在相依性，不能使用 320 作為自然海上影像獨立樣本數。只測可見線索，不推論國籍、真實身分、地點或實際救援決策。前一版 pilot 的 16 個照片風格來源與 32 退化變體必須分開報告。各類別少數正例與不平衡需明示；整體 accuracy 不能取代逐類別召回及 macro F1。後續需獨立照片風格資料及人工複核、盲測，才有外部效度。模型未真實驗收，不將合成測試或 mock 說成模型實測。

Ollama API 參考：https://ollama.com/library/d3 及 https://docs.ollama.com/capabilities/decision

Response integrity: an explicit truncation flag invalidates the entire image response even when all IDs are present. Nonfinite/overflowing JSON numbers are rejected during decoding, before the response reaches JSONL persistence; such a request is retained as a missing-result observation and the next image is evaluated. No raw invalid numeric JSON is copied into structured logs.
