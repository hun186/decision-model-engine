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

每張圖片以 images: [base64] 傳遞一次，questions 同時含 16 個獨立 noul 判斷，不拆 batch、不自動重試。這些分數不要求加總為 1；不得當作真實救援機率。保留 raw response、逐圖逐題 score、gold、threshold、各題正負樣本數、缺漏、F1、召回、Brier、per-scenario/per-variant、P50/P95、wall throughput、GPU 採樣及前後 tag digest。初次載入也計時；比較時注意快取及外部負載。中斷可保存已返回的 JSONL；相容的終止態成果可透過明示參數續跑。使用新輸出目錄；不要提交 benchmark 產物。

預設 20 種情境 × 16 組固定種子變化，獨立的場景配置而非一張圖的縮放副本：空海、軍艦外觀、漁船、貨船、帆船、救援艇、游泳者、疑似求救、貨櫃、漂流木、浮標、油膜外觀、重煙、雙船、霧中不明船影、白浪、空救生圈、漁船救生圈、貨船加漂流木、救援艇加落水求救。畫面是程序生成的圖像插畫，並非真實照片；同樣式模板存在相依性，不能使用 320 作為自然海上影像獨立樣本數。只測可見線索，不推論國籍、真實身分、地點或實際救援決策。前一版 pilot 的 16 個照片風格來源與 32 退化變體必須分開報告。各類別少數正例與不平衡需明示；整體 accuracy 不能取代逐類別召回及 macro F1。後續需獨立照片風格資料及人工複核、盲測，才有外部效度。模型未真實驗收，不將合成測試或 mock 說成模型實測。

Ollama API 參考：https://ollama.com/library/d3 及 https://docs.ollama.com/capabilities/decision

Response integrity: an explicit truncation flag invalidates the entire image response even when all IDs are present. Nonfinite/overflowing JSON numbers are rejected during decoding, before the response reaches JSONL persistence; such a request is retained as a missing-result observation and the next image is evaluated. No raw invalid numeric JSON is copied into structured logs.

## 影像級安全續跑（候選）
僅接受同版程式產生的終止態（非 running）成果；確認舊程序與 Ollama 請求已完全停止。範例：

    python -m dme.d3_vision_benchmark --model d3:2b-q8_0 --resume-from benchmark/d3-original --confirm-resume-stopped --out benchmark/d3-resumed

必須使用相同模型清單、資料集指紋、選定影像順序、variant、repeat、threshold、timeout、監控設定、程式/Python/endpoint。自建資料集預設讀取舊輸出 dataset/；外部或之前續跑的資料集須明示原 --dataset。驗證舊本機 OS 寫入鎖、summary/result 一致、JSONL SHA-256、逐圖答案 ID/有效分數及 raw response 一致、前後及當前模型 digest。僅完整影像請求重用；錯誤或未執行重新推論。來源只讀，新輸出目錄；128 MiB 單模型、256 MiB 全部來源 log 上限。無非正常斷電復原、遠端請求取消或不合作寫入者保護。統計分開 fresh/reused，GPU/latency/throughput 只觀測本次執行；不得當作完整不中斷效能。每模型至少三次當次完整新請求後，使用中位數延遲推估該模型未完成的新請求，不是跨模型總 ETA，也不保存跨程序 ETA 歷史。Windows OS lease 實機待驗。

## 統計診斷與配對比較（候選）
各模型 result.json 的 statistical_diagnostics 提供各 variant 首次 repeat 的正負例、缺漏、召回/特異度 nominal Wilson 95% 區間、0.1–0.9 門檻掃描、score >=0.9 高信心假陽性及 <=0.1 高信心假陰性。門檻掃描僅描述同一測試資料，不選最佳門檻、不改模型或業務政策。Wilson 假定獨立 Bernoulli 樣本；共用合成模板，僅供描述。paired_comparison.json 比較同一測試計畫內完整且 digest 驗證通過的模型，按 variant 分開、每場景等權、只用第一輪，核對相同場景/圖片/標籤。以 500 次固定種子、依情境分層的場景重抽樣估計 B-A 平均場景準確率差及條件式 95% 區間；不足 20 個場景或任一有標籤分層不足 2 張時不產生區間。非完整/身分未驗證的模型不參與配對。無多重比較校正、不宣稱顯著性或真實海況泛化，不自動選定模型、門檻或實際救援處置。

## 獨立寫實合成照片的雙人標註流程（候選）
僅匯入操作者自行提供、確認有權使用的虛構合成照片；不下載真實海事影像、不自動生成或標註真實照片。安裝 .[vision] 後：

    python -m dme.maritime_dataset prepare --images D:/maritime-synthetic-photos --out benchmark/d3-photo-review

建立去除圖片內嵌中繼資料的 PNG、匿名圖片 ID、inventory.json、兩份獨立空白 review_a.csv/review_b.csv 和 provenance.json、question_guide.json。每位審查者只看匿名圖片與題目指南，不看另一份標註、原始生成提詞或模型結果。逐題填 0、1、U（不確定），空白拒絕。操作者填寫 provenance.json 的來源場景 ID、生成家族、情境、兩個不同匿名審查者 ID 及三項明示確認，避免把同一基礎場景的衍生圖算作獨立樣本。這些確認不是系統對實際盲審的證明。原檔與生成工作區不得提交公開 repo。

    python -m dme.maritime_dataset build --review benchmark/d3-photo-review --out benchmark/d3-photo-reviewed --min-positive 50 --min-negative 50

只採兩人同意的 0/1，分歧或不確定為 null，不猜測或自動仲裁。驗證匿名 ID/圖片 SHA-256、像素重複、完整標註與來源場景唯一性。review_quality.json 逐題列正負例、未知、分歧、雙方均二元時的一致率及不足 50 正例提示；min-positive/min-negative 是可選強制門檻（預設 0）。像素完全重複拒絕，但近似圖與實際來源獨立性仍需人工核對。兩人一致不等於客觀真值或外部效度。建置最後才寫 dataset.json；不含審查者 ID 或原始檔名。

    python -m dme.d3_vision_benchmark --dataset benchmark/d3-photo-reviewed --model d3:2b-q8_0 --model d3:4b-q8_0

新 schema 與插畫/Pilot 分開測試。此工項只提供匯入及標註工具，尚無新增獨立照片語料、人工標註或真實推論成果。先確認實際標註品質再做大型實驗，不得依分數自動採取救援或其他現實處置。

匯入新 reviewed-photo schema 時再核對 review_quality.json 雜湊、標籤數量、固定問題契約及唯一 base 場景，防止意外混入不一致的版本。此非密碼學簽章或獨立標註證明。具非全不透明 alpha 的影像拒絕，避免去除 alpha 時暴露原本不可見的像素；請先由操作者確認不透明版本後再標註。

## 本機圖片標註 Web UI（候選）
完成 prepare 後，先啟動標註者 A 的本機工作區：

    python -m dme.maritime_review_ui --review benchmark/d3-photo-review --role a

使用終端機印出的 127.0.0.1 網址及 # 臨時權杖，直接看單張圖、16 題有/無/不確定、清除答案、儲存草稿、上一/下一張、跳到下一張未完成。全部作答才計入完成；未儲存切換有確認。A 結束服務後，另一位標註者在自己的瀏覽器以 --role b 啟動。只開啟本次選定 CSV，不提供讀取另一位答案、原始檔名、提詞、provenance 或模型分數的 API。瀏覽器端不是多使用者安全邊界；使用同一 OS 帳號的人仍可直接讀取本機檔案，須由操作者維護獨立盲審。不得公開端口、分享權杖或自行改成區網監聽。

使用本機 OS lease 阻止合作式 UI/資料集 build 同時開啟，CSV 原子替換與版本雜湊拒絕過期分頁覆寫；不保證阻止不合作外部程式或突然斷電，請勿在 UI 運行時以 Excel 編輯檔案。圖片載入與儲存檢查 inventory/圖片雜湊。每次啟動新權杖、loopback only、Host/Origin 檢查、無 CORS、無公開部署，沒有模型呼叫。停止服務後仍須完成 provenance 並執行原本 build，雙方任一未完成不得建置。Windows NTFS 實機及真實人工標註仍未驗收。

## D3 文字決策 Benchmark（候選）
與圖片測試分開執行，沿用 System One 的 NOUL/Choice 回應驗證及內建合成 Stress40/100/200。初期僅明示 D3 tag、literal loopback HTTP、內建資料集及單 Worker；不加入預設 --discover、不新增正式 DME_BACKEND、服務模型 profile、不自動啟用或下載模型。16 題為保守程式上限，不是模型實測上限；較大的 Batch 記為 unsupported_batch，不宣稱模型不支援。用已安裝的 D3 tag，例如：

    python -m dme.native_matrix --no-config --model d3=d3:2b-q8_0 --probe-only --batches 1,4,8,16 --repeat 1 --out benchmark/d3-text-probe

    python -m dme.native_matrix --no-config --model d3=d3:2b-q8_0 --model d3=d3:4b-q8_0 --datasets 40 --quality-only --quality-batches 5,10,16 --compare-shared --case-workers 1 --out benchmark/d3-text-quality

先確認 probe 再執行品質試驗。可加 --plan-only 檢查計畫（明示模型且無 discover 不會連線）。如 Choice 或 NOUL 合約、Context、截斷或資源不相容，保留失敗/阻擋結果，不以文字生成補救。真實 D3 NOUL/Choice、品質、效能、Context 及最大 Batch 尚待實機驗證。正式服務維持 Kev/Clef。此更新涉及 dme/*.py 指紋，舊版中斷成果須使用原版程式續跑，不放寬既有驗收。

## D3 實機快速驗收（候選）
先安裝 .[vision] 和操作者選定的 Ollama 模型，再執行：

    python -m dme.d3_acceptance --model d3:2b-q8_0 --model d3:4b-q8_0

每模型至多五個 System One 推論請求：兩個相反文字控制（共用 NOUL/Choice 問題）、兩張紅/藍圓形圖（相同 state 與問題、不同像素）、一張程序海事插畫的全部 16 NOUL 問題。核對前後模型 digest 及 server metadata；沒有已安裝模型時不推論、不下載。acceptance.json 分別保存契約驗證、控制題一致性、耗時、HTTP 錯誤及 metadata。passed 僅表示這五個小型測試通過，不代表品質、GPU 全載入、最大 batch/context、實際海事情境或機率校準。失敗不自動重試、不啟動完整測試、不改正式配置。仍須分別執行原影像及文字 Benchmark。僅 literal loopback HTTP；同一模型依序執行，非遠端/正式服務驗收。Ctrl+C 保留先前完成模型結果；不提供中斷模型的續跑。

## 真實公開照片優先（候選）
程序插畫退回功能 smoke，預設 20 張，推論必須明示 --procedural-smoke；--dataset-only 不連線。舊文件中無 --dataset 的大規模插畫命令已不再是建議品質測試。真實照片先使用 SeaDronesSee ODv2 官方 validation（1,547 張；測試標籤不公開），作者授權 CC0-1.0，來源 https://github.com/Ben93kie/SeaDronesSee 與 https://seadronessee.cs.uni-tuebingen.de/dataset ，分類參考 https://seadronessee.cs.uni-tuebingen.de/wacv23_SeaDronesSee 。此工具無下載器；操作者取得官方檔案後，提供已核對的 image_id,scene_group CSV（一組對應原始拍攝片段或同一場景，不可隨意每張圖給不同組）。

    python -m dme.maritime_public --images /path/to/val/images --annotations /path/to/instances_val.json --groups /path/to/verified_groups.csv --confirm-official-validation-and-groups --limit 500 --out benchmark/d3-sds-val

只依正向標註轉成三個明確可支持的原問題（swimmer/person_in_water、boat/vessel_visible、life_saving_appliances/lifesaving_gear）；所有其他標籤為 null，無自動負例、無遇難判定、無船種推論。排除 ignored/crowd 標籤、超出圖面的框、重複像素；每個人工確認來源組最多一張，固定種子選取。保留原解析度、移除 metadata、JPEG 95 重編碼，超出上限拒絕，不自動縮圖；重編碼仍可能影響微小目標。來源檔雜湊、來源組表雜湊、每題正例數及實際取樣量見 source_report.json。不保存位置或飛行資料，不發布圖片。僅正例 recall/缺漏及延遲等描述性結果；不輸出 precision/F1/accuracy/calibration 或配對準確率。仍需人工負例及獨立資料集才能作完整品質評估。原始下載及真實格式整合未實測。

    python -m dme.d3_vision_benchmark --dataset benchmark/d3-sds-val --model d3:2b-q8_0 --model d3:4b-q8_0 --model d3:9b-q8_0 --model d3:27b-q8_0 --out benchmark/d3-sds-evaluation


### SeaDronesSee 原始資料取得與來源組草稿（候選）
官方下載目錄：https://macvi.org/dataset （SeaDronesSee → Detection v2）或 https://seadronessee.cs.uni-tuebingen.de/dataset 。取得 validation 圖片及原始 COCO 標註，不必下載 train/test。另有 https://huggingface.co/datasets/dronefreak/SeaDronesSee （轉換版，不可直接冒充原始 COCO 檔）及 DataEval 驗證集參考 https://dataeval.readthedocs.io/en/v1.2.1/notebooks/tt_monitor_shift.html 。DataEval 顯示 category 0 為 not_used，匯入器兼容此別名，不增加任何計分類別。原作者 README 的 source.video 範例為追蹤資料，ODv2 實際欄位完整度未驗證。

    python -m dme.maritime_public --annotations /path/to/instances_val.json --draft-groups --out benchmark/d3-sds-groups

產生 groups_draft.csv 與 group_draft_report.json。只依明確 source.video 影片檔名保守分組；無影片欄位不自動分組；不使用位置、時間、相鄰畫格作獨立場景依據。操作者審查合併同場景的不同影片組後，另存 verified_groups.csv，再使用既有 --confirm-official-validation-and-groups 匯入命令。原始同一影片不能被分成不同組。報告候選組數是上限，不保證取得 500 個獨立場景。不要把 draft 當成已核對。下載環境 DNS 失敗；本輪未取得原始影像/標註，未做實景推論。

## Core8 寫實 Pilot（候選）
新增明示 schema d3-maritime-core8-pilot-v1，固定 8 個 predicate ID：vessel_visible, small_vessel, person_in_water, person_distress_cue, lifesaving_gear, floating_obstacle, rough_or_low_visibility, multi_target_scene。每張 base image 一次呼叫，8 題一起回傳，unknown 不計分；既有 16 題與 reviewed/public schemas 不變。使用 --dataset /path/to/dataset-core8.json（不是資料夾；資料夾仍讀取 dataset.json）。本輪另有實際 40 張 AI 合成照片風格 Pilot ZIP，外部交付而非提交圖片至 repo；8 類各 5 張、32 個純接觸表照片格、8 個資訊圖照片區域，未經獨立雙人審查、解析度低、生成家族相關，僅探索性評估。附 16 題相容 manifest 供現行 main 先行執行。尚未實機推論或擴充 120 張。程式指紋變動，舊續跑使用舊版本。

## D3 區網 Ollama 整合（候選，覆蓋先前 loopback-only 說明）
三個 D3 測試入口重用既有 RFC1918 IPv4 HTTP policy，明示 --trusted-lan-http；無帳密、環境代理、redirect 或正式服務啟用。僅合成測試；影像外部 manifest 另需 --confirm-lan-dataset，操作者確認是有權傳輸、非敏感虛構圖片及問題內容；此為操作者確認，程式無法證明內容分類。公開真實照片 schema 仍限本機。文字保留內建 fixture、單 worker、16 題保守 cap。遠端影像 GPU 預設 none，禁止 local；可選 --gpu-monitor ssh --gpu-ssh-target user@host（既有 SSH host key 及非互動金鑰登入），僅 whole-device/操作者確認關聯，不代表 Nginx 路由歸屬。18080 僅視為指定 endpoint，無雙卡併行或負載平衡一致性保證。報告不含 IP 或 SSH target，續跑指紋含監控設定與 endpoint；舊版續跑仍需原版。

Windows CMD/Linux 共用單行指令（資料集必須事先存在，H100 必須安裝指定 tag）：

    python -m dme.d3_vision_benchmark --url http://192.168.0.134:11434 --trusted-lan-http --confirm-lan-dataset --dataset data/D3_Maritime_Pilot40/dataset-core8.json --model d3:2b-q8_0 --model d3:4b-q8_0 --model d3:9b-q8_0 --model d3:27b-q8_0 --out benchmark/h100-d3-pilot40

    python -m dme.d3_acceptance --url http://192.168.0.134:11434 --trusted-lan-http --model d3:2b-q8_0

    python -m dme.native_matrix --no-config --url http://192.168.0.134:11434 --trusted-lan-http --model d3=d3:2b-q8_0 --probe-only --batches 1,4,8,16 --gpu-monitor none

未實測 Windows/H100/遠端 SSH，CI 使用 HTTP test doubles，不宣稱真實吞吐或 GPU 歸屬。Pilot40 仍未提交圖片至 repo，需使用先前已交付資料包或 Git patch。

續跑遠端生成 smoke 的已保存圖片時，同樣必須再次明示 --confirm-lan-dataset（因為現在讀取既有檔案）及 --confirm-resume-stopped。傳輸確認每次獨立檢查並記入報告，不納入資料/執行指紋；原始資料雜湊、選取圖片、endpoint、監控、模型 digest、程式版本等既有一致性檢查不變。缺少確認仍在輸出建立及連線前拒絕。此修正覆蓋 #81 審查 P2。
