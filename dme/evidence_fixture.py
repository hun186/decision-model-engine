"""Synthetic evidence benchmark with exact Unicode source spans.

Labels are independent, hand-authored synthetic cases, not model output.
No inference occurs while constructing the fixture.
"""
from .core import MatchRequest

CASES = (
    ("wind", "日本政府宣布擴建離岸風力發電設施。\n農業部門維持原有灌溉計畫。",
     {"wind": ["日本政府宣布擴建離岸風力發電設施。"]}),
    ("power", "政府將增加資料中心電力供應。\n地方政府舉辦文化展覽。",
     {"power": ["政府將增加資料中心電力供應。"]}),
    ("both", "離岸風力發電場已取得擴建許可。\n地方學校舉辦活動。\n資料中心新增專用供電設施。",
     {"wind": ["離岸風力發電場已取得擴建許可。"], "power": ["資料中心新增專用供電設施。"]}),
    ("multiple", "第一座離岸風電場開始施工。\n地方政府修繕公園。\n第二座離岸風電場取得建設許可。",
     {"wind": ["第一座離岸風電場開始施工。", "第二座離岸風電場取得建設許可。"]}),
    ("negative", "報導僅介紹風力發電原理，沒有任何投資或建設措施。\n資料中心的歷史沿革不涉及新增供電。",
     {}),
    ("denial", "政府否認已核准離岸風電擴建，並表示目前沒有此項計畫。", {}),
    ("unicode", "🚀研究團隊發表成果。\n資料中心已啟用新增供電設備。",
     {"power": ["資料中心已啟用新增供電設備。"]}),
    ("english", "An offshore wind farm received construction approval.\nThe city opened a museum.",
     {"wind": ["An offshore wind farm received construction approval."]}),
    ("long", "離岸風電場已開始施工。\n" + "地方文化活動紀錄。" * 110 + "\n" +
     "離岸風電擴建工程獲得正式許可。\n" + "地方體育活動紀錄。" * 110 +
     "\n資料中心啟用新增供電設施。",
     {"wind": ["離岸風電場已開始施工。", "離岸風電擴建工程獲得正式許可。"],
      "power": ["資料中心啟用新增供電設施。"]}),
)


def fixture():
    requirements = [{"id": "energy", "title": "能源建設", "scope": "僅實際投資、已核准或已執行的措施；背景、否認及尚未核准的提議不算。",
                     "aspects": [{"id":"wind","focus":"離岸風力發電設施投資、核准、建設或擴建"},
                                 {"id":"power","focus":"資料中心新增電力供應或專用供電設施"}]}]
    # Long filler intentionally has many sentence candidates: a probe may
    # skip the window under the existing cap; that is a measured omission.
    data = {"documents": [{"id": d, "text": text} for d,text,_ in CASES],
            "requirements": requirements, "document_mode":"chunked",
            "chunk_chars":1000, "chunk_overlap":100, "question_batch":10}
    gold = {}
    for d, text, labels in CASES:
        gold[d] = {"energy": {}}
        for aspect in ("wind","power"):
            spans = []
            for quote in labels.get(aspect, []):
                if text.count(quote) != 1:
                    raise ValueError("ambiguous synthetic span")
                start = text.index(quote)
                spans.append({"char_start":start, "char_end":start+len(quote), "text":quote})
            gold[d]["energy"][aspect] = spans
    MatchRequest.model_validate(data)
    return data, gold
