# Decision Model Engine (DME)

獨立 API-first 決策服務。P0：Kev-9B v2 與 Clef-Flash 9B，零樣本、多面向共同推論。未經真實模型驗收，僅供 PoC。

## CPU 契約測試

    python -m venv .venv
    source .venv/bin/activate
    pip install -e '.[test]'
    python -m pytest -q

## H100 實機比較

在各自隔離的模型環境啟動已審查且固定版本的 SystemOne 服務，預設 loopback。Kev 官方伺服器：

    git clone https://github.com/jaredpalmer/kev.git
    cd kev
    # 先固定已審查的 upstream commit 與完整模型 revision
    uv sync --extra serve
    KEV_DTYPE=bf16 uv run --extra serve python -m kev.serve --run jaredpalmer/kev-9b --port 8008

Clef 官方 checkpoint 提供 joint_schema_model.systemone Python API。DME 提供獨立 text-only HTTP wrapper，需在獨立 CUDA 環境安裝官方模型卡相容版本的 torch、transformers、accelerate、safetensors、huggingface_hub、pillow，及 DME。先下載固定完整 revision 的官方 snapshot、審查其中 Python 程式碼，設定 CLEF_MODEL_PATH 為該本機目錄。不要從未核准的來源執行程式碼。

    export CLEF_MODEL_PATH=/path/to/reviewed/clef-flash/snapshot
    export CLEF_API_KEY='replace-with-long-random-key'
    uvicorn dme.clef_server:app --host 127.0.0.1 --port 8009

wrapper 只接受 text/noul，BF16 CUDA；以完整 state + schema 的 tokenizer 長度預檢，超過 16384 tokens 拒絕而非截斷。仍須實機驗證官方 snapshot 相容性與長度檢核。官方模型卡：https://huggingface.co/Cloudflare/clef-flash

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
