# D3 Maritime Photo-style Pilot40

40 張 AI 合成照片風格海事場景，八組各五張。不是實拍照片，不是正式驗收集。初步標註來自單次助手視覺核對，非雙人獨立標註。

- `images/`: 40 張原始照片格的 PNG（不含退化變體、不放大）。32 張取自兩批 4×4 接觸表、8 張取自 AI 生成資訊圖的純照片區域。低解析度與生成家族相關性是限制。
- `dataset.json`: 既有 DME 16 題 pilot schema，可用於 main 33be861。
- `dataset-core8.json`: 核心八題，須使用支援 `d3-maritime-core8-pilot-v1` 的 DME 版本（PR #80 尚待正式合併）。
- `labels-core8.csv`: 1 有、0 無、U 不確定（JSON null）。僅初步標註。未知不計分。
- `provenance.json`, `support.json`: 來源與解析度、SHA-256、每題有效樣本數。

## H100

解壓縮到 DME 專案的 data/ 下；先更新 main、安裝依賴，確認四個 Ollama tag 已安裝且本機 11434 可用。

```bash
git pull --ff-only origin main
python -m pip install -e '.[vision]'
unzip D3_Maritime_Pilot40.zip -d data
python -m dme.d3_vision_benchmark --dataset data/D3_Maritime_Pilot40/dataset.json --model d3:2b-q8_0 --model d3:4b-q8_0 --model d3:9b-q8_0 --model d3:27b-q8_0 --out benchmark/h100-d3-photo40-16q
```

這個相容命令不需 #80，160 次圖片請求、最多 2,560 個分數。核心八題版本待 #80 合併後，改用 `--dataset data/D3_Maritime_Pilot40/dataset-core8.json --out benchmark/h100-d3-photo40-core8`，160 次圖片請求、最多 1,280 個分數。不要混用兩種結果作同題比較。

確認資料集可以載入（不呼叫 GPU）：

```bash
python -c 'from dme.d3_vision_benchmark import load_dataset; m,r,_,_=load_dataset("data/D3_Maritime_Pilot40/dataset.json", {"base"}); print(len(r),len(m["questions"]))'
```

核心題定義：small_vessel 依可辨識小艇類型而非遠處像素大小；rough_or_low_visibility 為明顯風浪、濃霧或強逆光；multi_target_scene 至少兩種目標（船、水中人員、救生裝備、漂流障礙），兩艘船本身不算兩種。

來源場景不是統計獨立樣本保證；每題正例少、類別不平衡，不宜過度解讀準確率或罕見類別召回率，不提供真實世界校準。模型不得用於現實救援或其他操作決策。無實機推論結果。輸出路徑須不存在，若需重跑請換名稱。
