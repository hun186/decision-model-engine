# 長篇要項文字匯入（第一版）
POST /v1/requirements/compile，Bearer DME API Key，JSON {"text":"..."}。範例：demo/requirements_long.txt。
標記：各要項以【要項 ID】標題開始，其後可選【背景】與【範圍】；至少一個【面向 ID】描述，面向後可選【分工】，單位以逗號或頓號分隔。內容可跨行。保留每個區段原始字元區間（Unicode code point, zero-based, end exclusive）。
回傳的 requirements 可在確認後傳給 /v1/matches；requires_review=true。此階段不呼叫 LLM、不猜測未明示的要項或分工，也不會自動套用。未知標記及未分派文字拒絕，不把任意自由格式文件宣稱為成功解析。原始長篇文件的語意分解、教師 LLM 編譯及審核仍是後續工項。
