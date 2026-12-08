DME 實機案例與 40 要項壓力測試包｜2026-12-08
全部輸入均為虛構工程驗收案例，不是真實新聞、政策或投資消息。

一、文件
- dme-poc-5.json：先前交付的 501 字元／5 要項完整原始輸入。
- dme-poc-5-result.json：使用者回傳的 DME 實機結果，完整 JSON（僅去除終端機提示）。
- dme-stress-40.json：14,900 字元／40 原始要項，主測試，4 切片自動證據覆核。
- dme-stress-40-whole.json：相同全文、40 要項，只做全文相關性，不覆核證據。
- dme-stress-40-news.txt：完整虛構長文，方便人工檢閱。
- dme-stress-40-gold.json：獨立人工設計的核心事件證據及原文位置；20 正、20 負、22 核心證據關聯。
- evaluate_stress.py：離線評估分類、原文字元／核心證據涵蓋、成本；不會呼叫模型。
- run_stress_job.py：非同步任務提交、輪詢、結果保存；僅 Python 標準函式庫。

二、Windows Anaconda Prompt（已啟動 DME 及 SSH 通道）
cd /d "D:\shared\AIProjects\decision-model-engine\data"
將 ZIP 解壓縮至該目錄，確認檔案存在。
curl.exe -sS http://127.0.0.1:8000/health
curl.exe -sS http://127.0.0.1:11435/api/tags

三、主測試：同步 curl（與小案例相同 /v1/matches）
curl.exe -sS --fail-with-body http://127.0.0.1:8000/v1/matches -H "Content-Type: application/json" -H "Authorization: Bearer demo-key" --data-binary "@dme-stress-40.json" -o dme-stress-40-result.json -w "\nHTTP: %{http_code} | Time: %{time_total}s\n"
HTTP 200 後執行：
python evaluate_stress.py dme-stress-40-result.json

或者使用非同步任務（推薦長時間測試，與同步模式擇一，不要同時跑）：
set DME_API_KEY=demo-key
python run_stress_job.py
python evaluate_stress.py dme-stress-40-result.json
輪詢 Ctrl+C 不代表取消任務；可用 --job-id 原ID 繼續。現行進度為文件數，只有一篇文件時可能長時間顯示 0/1，並非必然卡住。重啟 DME 會遺失記憶體內任務。不得同時執行其他 DME 比對，否則可能 429。

四、全文直判對照（可先跑，非完整證據 E2E）
curl.exe -sS --fail-with-body http://127.0.0.1:8000/v1/matches -H "Content-Type: application/json" -H "Authorization: Bearer demo-key" --data-binary "@dme-stress-40-whole.json" -o dme-stress-40-whole-result.json -w "\nHTTP: %{http_code} | Time: %{time_total}s\n"
python evaluate_stress.py dme-stress-40-whole-result.json --input dme-stress-40-whole.json --out dme-stress-40-whole-evaluation.json

五、主測試靜態規格（非實機結果）
現有主分支支援 shadow_audit；shadow_grouped 尚未合併，故未採用。使用 chunked，chunk_chars=4300、overlap=200、audit_max_windows=4、audit_question_budget=108、negative_percent=100、question_batch=20。
依目前 DME 原文切片演算法：4 個視窗，候選段落數 23/24/23/17，各 <=25。每要項計畫追加 95 個問題（候選+overall+choice）；每要項預計 7 次模型呼叫。全部 40 條均覆核時，主測試基線 160 問題/8 呼叫，證據 3800 問題/280 呼叫，合計 3960 問題/288 呼叫（全部成功、同版程式條件下；實際結果以回傳為準）。
較大輸入可能超出 Ollama/模型有效上下文，或發生請求逾時（上游每次 HTTP 請求 timeout=120 秒）、502、覆核 failed。先確認模型上下文容量；必要時降低 question_batch，但保留原始測試設定做比較。不能以輸入字元直接換算模型 token，不能從前次耗時線性推估。四切片 low score 通常仍為 uncertain；不要把未命中等同確認不相關。

六、預期答案
CR01–03、CR06–22 為預期相關（20 條）；CR04–05、CR23–40 為預期不相關（20 條）。完整內容與核心證據由 gold JSON 提供。人工標準只涵蓋主要事件，不是所有相鄰補充事實；長文背景含刻意重複的資料整理敘述，用於負載及干擾，非代表性自然新聞樣本。合成標準不得推廣為業務準確率。
本包已離線檢查 JSON、字元位置、切片上限及問題預算，尚未在 H100 執行主測試。請回傳 result.json 與 evaluation.json，以完成實機比較。
