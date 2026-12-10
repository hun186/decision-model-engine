# Decision Model Engine (DME)

獨立 API-first 決策服務。P0：Kev-9B v2 與 Clef-Flash 9B，零樣本、多面向共同推論。未經真實模型驗收，僅供 PoC。

## CPU 契約測試

    python -m venv .venv
    source .venv/bin/activate
    pip install -e '.[test]'
    python -m pytest -q

## H100 實機比較

在各自隔離的模型環境啟動已審查且固定版本的 SystemOne 服務，預設 loopback。Kev 官方伺服器：

    # Review and pin upstream code and weights before launching.
    # See docs/h100-runbook.md for required environment variables.
    bash scripts/launch_kev.sh

Clef：於獨立 CUDA 環境安裝官方相容依賴，下載並審查固定完整 revision 的 snapshot。設定 `CLEF_MODEL_REVISION`（40 字元 SHA）、`CLEF_MODEL_PATH`（basename 必須為該 SHA）、`CLEF_API_KEY`，再啟動：

    bash scripts/launch_clef.sh

兩款模型都應先依 docs/h100-runbook.md 執行模型身分預檢。Clef wrapper 只接受 text/noul，BF16 CUDA；超過完整 state + schema token 容量即拒絕，真實 GPU 驗收尚未完成。

在 DME 環境，服務就緒後：

    export KEV_URL=http://127.0.0.1:8008
    export CLEF_URL=http://127.0.0.1:8009
    python -m dme.benchmark --backend kev --batches 1,5,10,20 --out benchmark-results-kev.json
    python -m dme.benchmark --backend clef --batches 1,5,10,20 --out benchmark-results-clef.json

比較分數偏移、決策一致率、F1、召回率、配對/秒、文件/秒。順序測試可能有 warm-cache 偏差；正式比較需同硬體、精度、版本、冷/熱快取分組、重複測試及 VRAM 紀錄。不能將 mock 或合成 gold 當實機準確率。每批為面向數，並非父要項數；此版資料每篇僅 20 個面向，不能測出 50 或 100 題的真實負荷。

## API

    export DME_BACKEND=kev  # 或 clef
    export DME_API_KEY='replace-with-long-random-key'
    uvicorn dme.api:app --host 127.0.0.1 --port 9012
    curl -H "Authorization: Bearer $DME_API_KEY" -H 'Content-Type: application/json' --data-binary @demo/input.json http://127.0.0.1:9012/v1/matches

Swagger: /docs。預設同機 loopback；未提供 TLS、多租戶、正式資料隔離、非同步任務。不可直接公開服務。配置 KEV_API_KEY/CLEF_API_KEY 可提供上游 Bearer key；模型 ID 可透過 KEV_MODEL/CLEF_MODEL 覆寫。僅允許服務端配置上游網址；遠端必須 HTTPS。

## Demo 與限制

32 篇虛構中文文本，10 條結構化要項、20 個面向，640 組預期判定。gold 是合成情境標籤，非獨立業務標註。無敏感真實資料。尚無自由格式解析、長文證據定位、業務 Web GUI、Excel、英文題目 A/B、GPU 併發、訓練資料工廠、模型實機驗收。初始 0.8 門檻未校準。拒絕已明示截斷，但無 tokenizer 精確預檢；Clef wrapper 已實作完整 token 預檢，真實 GPU 及 snapshot 驗收尚未執行。未執行正式部署。歷史原件與通用 AI 框架尚待移轉。

上游契約：https://github.com/jaredpalmer/kev#api 及 https://huggingface.co/Cloudflare/clef-flash#jev--systemone-api

## D3 靜態海事影像 Benchmark（候選）

    python -m pip install -e '.[vision]'
    python -m dme.d3_vision_benchmark --model d3:2b-q8_0

預設生成 320 張模板分層的合成插畫，每張一次請求、16 項獨立機率。可匯入先前 pilot dataset.json；僅本機 Ollama，無自動下載/部署。詳見 [操作與限制](docs/d3-maritime-vision-benchmark.md)。
