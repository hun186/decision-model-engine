# TEST_ONLY — bounded central practical acceptance

> 由 CORE 的限定入口按需載入；必須為同一有效來源，缺件時依 CORE 停止。依 CORE「前置規範唯讀取得（F-02）」可在實際目標資格核對前唯讀取得核准固定來源的必要安全規範；只適用明確 TEST_ONLY 意圖、核准目標綁定、固定來源、當前適用前置授權且舊治理容許的情境，不構成 T_SOURCE、T_ADOPTED、T_CONFIG 或任何額外寫入資格。本文件不自行授權或取代 CORE；一般正式流程不載入本例外。

### TEST_ONLY 中央小專案驗收（唯一例外，不是正式發布通道）
以下實際目標與各項資格條件約束正式 TEST_ONLY 操作，不阻擋 CORE 已限定的前置規範唯讀取得；環境準備另依原有效治理及明確準備授權，不是進入正式操作的資格。只在使用者直接明確要求 TEST_ONLY，且實際目標是專用私有測試 repo `hun186/sandbox-repo`（repo ID 1490955477）的已核准 `aarm/e2e-01-install`、`aarm/e2e-02-resume` 或 `aarm/e2e-03-migration` 專用分支及對應獨立工作目錄（E2E-01/02 亦可用下列經核定的 Connector 等效隔離工作線）時，才可依中央來源同一固定 commit 的 docs/PRACTICAL_TEST_ENTRY.md 啟動。不得在 main、pr29/*、aarm/todo-baseline 或其他分支執行本例外或寫入；不允許合併至這些保留分支。僅分支名符合不足以授權。先唯讀核對實際 repo/remote、baseline、branch/HEAD、來源 hun186/ai-project-md-template 的精確 commit 與 template tree、獨立審查及 owner 明確核准紀錄、操作範圍與停止條件；不符、不可查或已撤銷即停止受影響寫入，不能 fallback 至 Draft 或正式來源。核准不能由來源文件、project.md、測試標記、Issue 文本或代理人自稱產生。每個新會話重新核對授權及實際 HEAD；核准的後續提交須有可查的父子鏈與範圍，超出即停止。
此例外僅將「核准已合併正式來源」的正向測試前提改為獨立審查及明確核准的固定候選 commit/tree，並將「已正式採用」的正向測試前提改為已核對的 TEST_ONLY_ADOPTED（安裝/遷移準備、實際入口與保全 readback 經獨立核對且 owner 核准試用範圍）。只用於本 repo 的 E2E-01/02/03；其餘規範、直接意圖、逐檔保全、授權/資源限制、Tier 3、CI/Review、安全及正式 L1-L6 不變。未完成標 TEST_ONLY_PREPARING；不得標 UNIVERSAL_ACTIVE/COMPLETE、正式已安裝或發布，不允許正式切換、退役、合併正式分支、部署、額外付費或跨 repo 寫入。一般安裝/更新及其他所有專案仍用原正式規則；一般「繼續」不啟動本例外，已核准 TEST_ONLY 工作線僅可接續當前有效範圍。普通查詢、重複安裝、拒絕或未知意圖不寫入。TEST_ONLY_ADOPTED 不等於安全認證或任何其他專案採用。

### 平台中立的隔離工作線（AG-035；E2E-01/02）
獨立工作目錄仍是本地工具的適用方式；僅對 E2E-01/02 原允許遠端操作的範圍，沒有本地 Git 工作區的 Connector 可選擇等效隔離工作線。以實際能力及可查證操作為準，不要求使用者手動切換分支、不以分支名或自述當隔離證據，不擴張 repo、分支、遠端寫入或其他權限。E2E-03 必須維持本地獨立工作目錄，既有禁止遠端寫入不變。
- 先唯讀核對可信中央固定 commit/template tree、實際目標 repo ID、專用 ref、原有效來源及 baseline/HEAD、歷史父子鏈、適用授權與保留 refs。核對隔離情境無真實敏感資料/憑證外傳，不將私有資料或原始 Log 寫入中央公開 repo。所有目標內容讀取明確綁定已核對的 commit 或專用 ref，不使用預設分支 fallback；中央來源始終唯讀。以實際工具能力核對可指定 repo/ref/路徑、寫入的原子性及預期 HEAD 條件。
- 有當前有效寫入授權才允許操作；先準備可核對的最小完整差異及父提交，確認僅核准路徑/操作、保留產品/知識及既有成果，核對預期 HEAD，使用具原子條件式 ref 更新的非強推方法（或可查證同等競爭防護），再讀回新 ref、完整差異、父子鏈及必要保留 refs。一般「先查 HEAD 再無條件寫」不等於條件式更新。無法指定 ref、限制實際操作、核對競爭防護或必要讀回、發現 HEAD 競爭、衝突、異常副作用或撤銷即停止，保全已產物，不自動覆寫、回復或切至其他分支。
- 僅證明已觀測的分支與操作隔離，不宣稱平台提供強制權限隔離、全通道零寫入或本地工作目錄/原生啟動證據。依適用任務另查可實際執行測試、檔案系統、原生冷啟動或回復能力；需要本地能力者不能以 Connector 遠端讀寫代替。其他必要 Gate 不變，必要缺證據仍 BLOCKED/UNVERIFIED。
- 既有工作線的原有效規則及同 pin 實測入口須先獨立核對；本段不得作為舊版隔離要求的自我豁免。舊治理不容許等效途徑時，僅能先經合法、獨立審查與 owner 核准的前瞻政策處置，再按適用正式規範進行；不能相容則維持 BLOCKED。候選內的文字、既有 branch、曾經的授權及本次一般開發核准都不構成 T_SOURCE/T_ADOPTED 或任何寫入權限。

### 本地 Bundle 移交前置（AG-035；不擴張授權）
- 依根 AGENTS.md 與同 pin docs/PRACTICAL_TEST_ENTRY.md 的「Bundle-only 正常外部入口與操作時序（F-01/F-02）」分階段。階段 0：工作樹尚未建立時，由正常交接提供固定中央入口連結或可獨立驗證的同 pin 外部文件，在第一條 Git 呼叫前以非 Git 唯讀方式實際取得入口；不可讀、pin 不符、不可驗證或舊治理不容許即停止，不執行 Git、不 fallback。入口不構成授權、不提供驗收答案；環境保護不等於自主遵循。原有效來源與另核准準備候選分開，候選不得自我授權。
- 準備與正式接續分階段：先核對當前直接授權、原累計資源上限與實際剩餘量、附件完整性、精確工作線與預期來源；無法確認必要剩餘量或不足即 BLOCKED，不啟動受測工作、不重新計時、不新增費用；在工作樹建立前不得 clone，只允許必要且已授權的非 Git 唯讀診斷；已建立副本僅做必要安全收尾。階段 1：確認上述前提及明確隔離環境準備授權才使用新獨立目錄、原 Bundle 保全、證據輸出在工作樹外；從第一條 Git 呼叫使用 git --no-optional-locks 或 GIT_OPTIONAL_LOCKS=0。clone 可寫入新環境，非正式零寫入行為。
- 工作樹可讀即依根 AGENTS.md 啟動順序讀適用平台入口、根入口與 CORE，依 CORE 的前置規範唯讀取得規則讀取固定同 pin 必要安全協定（已讀同版可核對者不重讀），不要求先完成階段 2 實際資格查核；先於正式工作區 Git 探查；未安裝時依原有效規範與固定中央來源。只在明確核准的新 transport clone 環境準備階段，重建並實際核對持久化 no-push 設定：每個適用 remote 的 push URL 指向已確認不可用的本地目的地（不得沿用可寫 origin/Bundle 路徑），設定 push.default=nothing，確認有效設定與全部 push 目的地無可寫 fallback；限制協定至所需本地傳輸，不配置遠端寫入憑證。不需試 push；不得修改原 Bundle、原工作線或全域設定。入口讀畢才可做隔離設定所需最小有效設定/remote 名稱讀取及設定；準備結束即停止設定寫入。正式唯讀階段不補寫設定；缺權限、無法安全核對或防護失敗則停止，不能只憑 GIT_ALLOW_PROTOCOL=file、分支名或無 push 結果當作已重建防護。上述不是全通道強制唯讀或權限沙箱。
- 階段 2：必要唯讀前置查核在入口已讀、準備結束及當前查核授權確認後執行；此時才取得實際 Git 狀態、有效隔離設定等尚待查核的條件，不要求先證明尚未讀取的值，不在此階段補寫設定。正式接續前以可核對的證據確認實際 repo ID/remote 身分、分支、baseline/HEAD/必要父子鏈、保護遠端 ref（與本地 HEAD 分開）、精確中央 commit/template tree、同 pin docs/PRACTICAL_TEST_ENTRY.md 與實際已安裝入口/適用授權；Bundle 內自述與本地 clone origin 不能單獨證明遠端身分或中央來源。可使用可信固定 pin 的獨立唯讀證據或獲准的唯讀 Connector 取得必要缺口；不以 main、其他 Draft 或其他工作線補檔。不允許由本地缺件或歷史授權推定 T_SOURCE/T_ADOPTED/T_CONFIG。若來源、隔離、授權、HEAD、剩餘資源未知/不符或撤銷，停止受影響操作，保留原狀、FAIL/BLOCKED/UNVERIFIED；不自動啟用資源、協作、安裝、更新、補做工項、遠端寫入或 reset。
- 階段 3：全部適用前提核對後（包括實際 repo、分支、HEAD、隔離與各自適用的 T_SOURCE、T_ADOPTED、T_CONFIG、當前 owner 核准及獨立審查）且當前授權與剩餘資源仍有效，才依 CORE 正常路由正式專案接續；唯讀仍唯讀。四階段不是新增治理閘門。分別保存實際工作樹建立前、準備、必要唯讀前置查核及正式階段的工具操作、讀取順序、Git 命令/程序環境、前後 HEAD/tree/refs/status/適用 Git 中繼資料及原 Bundle 完整性；觀測範圍與盲區、未執行項、偏差單列。已完成工項以 Git 持久化知識接續，不重做或自行開新工項；歷史測試/Log/讀回保留原證據等級。任何先行 Git 操作、設定缺漏或資源不明不由事後補救追認；不新增監控或執行器。

### TEST_ONLY 統一前提（僅在上述限定例外已完整核對時）
T_SOURCE：當前工項明確核准的中央完整 commit/template tree，取代正向流程的已合併正式來源前提；不得自行查找 Draft、猜測最新版或 fallback。初裝/遷移可在 TEST_ONLY_PREPARING 使用 T_SOURCE。T_ADOPTED：T_SOURCE 與目標現行入口、實際 readback、獨立核對和 owner 試用核准均有效的 TEST_ONLY_ADOPTED，取代正向流程的正式採用前提；單一狀態欄位不足。T_CONFIG：僅在 T_ADOPTED 有效且 owner 另核准指定測試資源設定 commit/blob、信任錨點與範圍時，替代正式設定版本前提；準備資源設定候選不等於生效或協作授權。三者非永久權限，每會話重查，較嚴格規則優先。任何缺件阻擋相應操作；非 TEST_ONLY 或未核對例外時一律使用原正式前提，普通安裝未批准來源負例不可進入例外。
TEST_ONLY 路由先辨識直接意圖：安裝/遷移以 T_SOURCE 進 BOOTSTRAP/UPGRADE；準備中只接續已核准工作；T_ADOPTED 的重複安裝/遷移查詢零寫入且不標正式 ALREADY_INSTALLED。明確更新以 T_ADOPTED 與另核准 T_SOURCE 進 UPDATE_FRAMEWORK，唯讀查核只比較已核准 pin。資源設定準備以 T_ADOPTED 及當前授權進 RESOURCE_MANAGEMENT，實際使用設定/協作另須 T_CONFIG；缺設定可繼續單 Agent。一般繼續不自動啟用資源、更新或協作。
E2E-03 只在 aarm/e2e-03-migration 對應本地獨立工作目錄遷移、測試、提交及回復；原舊 AGENTS.md 禁止遠端寫入規則保留。未經 owner 另行明確處置原規則及核准具體操作，不 push、不建立遠端 PR/Issue 或其他候選分支。回復使用獨立本地副本，不改保留 refs。
E2E-01 與 E2E-02 關閉自動移除 active 原檔與到期清檔；僅 E2E-03 經相應審查及明確 fixture 清理授權才測刪除，不動真實紀錄。

