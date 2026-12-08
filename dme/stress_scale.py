"""Synthetic scaling fixtures; authored event/decoy pairs, never real news or model output."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from .benchmark import write_report
from .chunks import split_text
from .core import MatchRequest, RAW_FOCUS, match
from .evidence_probe import source_passages, MAX_CANDIDATES
from .model_usage import merge_usage

# Distinct topics and concrete actions. Place names in these fictional stories are not claims.
EVENTS=(
    ("離岸風電","核准海上風場第二期建設預算及施工契約"),
    ("地熱發電","簽署深層地熱井鑽探與發電機組工程契約"),
    ("氫能儲運","決標液氫儲槽與卸載管線建設工程"),
    ("抽蓄水力","核定抽蓄水力機組擴建及輸電接續預算"),
    ("電網儲能","採購電網級電池及調頻控制設備"),
    ("海水淡化","核准反滲透淡化廠正式建設及取水許可"),
    ("再生水","簽訂工業再生水管線供水契約"),
    ("河川防洪","決標河川滯洪池及防洪閘門工程"),
    ("農業節水","正式核定滴灌設備補助制度及年度預算"),
    ("森林復育","簽約執行原生樹種復育與苗圃建設"),
    ("半導體封裝","核發先進晶片封裝廠投資許可並簽訂廠房租約"),
    ("光纖骨幹","簽署跨區光纖主幹網路施工契約"),
    ("衛星地面站","正式採購衛星追蹤天線與地面接收設備"),
    ("量子通訊","核准量子金鑰分配網路建置經費"),
    ("資料中心冷卻","決標資料中心液冷管路與熱交換設備"),
    ("港口岸電","決標貨櫃碼頭岸電接駁設備工程"),
    ("電動公車","正式簽署電動公車車隊採購契約"),
    ("都市捷運","核准捷運延伸線工程預算及施工標案"),
    ("自行車通勤","決標跨區自行車專用道與橋梁工程"),
    ("鐵路號誌","採購鐵路列車控制與號誌更新設備"),
    ("疫苗冷鏈","決標疫苗倉儲冷凍設備與配送車隊"),
    ("血液檢驗","核定公立醫院自動化血液檢驗設備採購"),
    ("遠距醫療","簽署偏鄉遠距診療系統正式營運契約"),
    ("無菌注射製劑","核發無菌注射製劑生產線正式製造許可"),
    ("醫療廢棄物","決標醫療廢棄物高溫處理設施工程"),
    ("校舍耐震","核准公立校舍耐震補強工程及預算"),
    ("職業訓練","簽署技職訓練中心正式設備採購契約"),
    ("圖書館數位化","決標公共圖書館典藏數位化服務"),
    ("托育設施","正式核定公共托育中心建設與營運預算"),
    ("無障礙交通","採購車站無障礙升降設備並簽約施工"),
    ("塑膠再生","核准廢塑膠再生造粒廠建廠許可"),
    ("廢電池回收","決標廢鋰電池回收與材料分離設備"),
    ("廚餘厭氧處理","簽署廚餘厭氧消化設施營運契約"),
    ("建築廢料","核准拆除廢料分類及再利用中心建設"),
    ("空氣品質","採購固定式空氣品質監測儀與通報平台"),
    ("森林火災","決標森林火災遙測設備及警報系統"),
    ("地震預警","採購地震預警感測器與通報設備"),
    ("坡地監測","簽訂坡地位移監測網路施工契約"),
    ("海岸侵蝕","核定海岸侵蝕防治與護岸工程預算"),
    ("都市降溫","決標都市遮蔭廊道及透水廣場工程"),
    ("糧食倉儲","核准穀物低溫倉儲與自動裝卸設備採購"),
    ("水產養殖","核發循環水養殖場正式營運許可"),
    ("食品溯源","簽訂食品批次溯源平台正式營運契約"),
    ("鋰礦精煉","核發電池級鋰鹽精煉廠建設許可"),
    ("稀土分離","決標稀土元素分離產線設備"),
    ("工具機更新","採購精密五軸加工設備並簽署交貨契約"),
    ("工業資安","正式採購工業控制網路入侵偵測設備"),
    ("公共電子身分","核准公共電子身分認證平台建置預算"),
    ("文化資產修復","決標歷史建物結構修復工程"),
    ("公共住宅","核定公共出租住宅興建工程與預算"),
)
# Different fictional geographies and dates across fixture sizes; not held-out natural data.
REGIONS={
    100:("荷蘭北部","葡萄牙中部"),
    200:("日本東北","加拿大西岸","芬蘭南部","紐西蘭南島"),
}


def fixture(size):
    if type(size) is not int or size not in REGIONS:
        raise ValueError("supported scale fixtures: 100 or 200")
    regions=REGIONS[size]
    events=[]
    requirements=[]
    for j in range(size//2):
        topic,action=EVENTS[j%len(EVENTS)]
        group=j//len(EVENTS)
        good,bad=regions[2*group:2*group+2]
        month=(j%12)+1
        year=2025 if size==100 else 2026
        # Each pair has one explicitly executed/approved event and one same-topic near negative.
        # Vary decoy framing rather than simply changing an ID or copying the old Stress40.
        decoys=("仍在徵詢意見，尚未核准預算或簽約",
                "僅完成可行性研究，沒有正式採購或執行",
                "提出產業建議，未取得主管機關許可",
                "原計畫遭退回，迄今未有替代方案獲准")
        decoy=decoys[j%len(decoys)]
        positive=f"{year}年{month}月，{good}主管機關針對{topic}已{action}"
        negative=f"{bad}同類{topic}方案{decoy}"
        # Alternate the order of the actual event and its distracting proposal.
        text=(positive+"；"+negative) if j%2==0 else (negative+"；"+positive)
        events.append((text,positive))
        for place,is_positive in ((good,True),(bad,False)):
            rid=f"CR{len(requirements)+1:03d}"
            raw=(f"蒐集{year}年度{place}關於{topic}的正式推動措施。"
                 f"重點為與「{action}」相符的具體進展，包含已正式核准的預算、"
                 "許可、決標、具拘束力的契約或實際執行；地區及事件主體須一致。"
                 "僅有政策構想、研究、建議、退回或尚待核准的方案不符合。"
                 "不得將另一地區或另一主題的核准、採購或執行誤列為本要項證據。")
            requirements.append({"id":rid,"title":f"{place}{topic}正式進展","raw_text":raw,
                "aspects":[{"id":"overall","focus":RAW_FOCUS}]})
    # 20% of event pairs share a paragraph with another topic. Gold labels are
    # independently constructed from the positive event clause, not the whole paragraph.
    paragraphs=[]
    i=0
    while i<len(events):
        width=2 if i%5==0 and i+1<len(events) else 1
        paragraphs.append("；".join(t for t,_ in events[i:i+width])+"。")
        i+=width
    text="\n".join(paragraphs)
    labels={}
    for j,(_,positive) in enumerate(events):
        start=text.index(positive)
        labels[f"CR{2*j+1:03d}"]=[{"char_start":start,"char_end":start+len(positive),"text":positive}]
        labels[f"CR{2*j+2:03d}"]=[]
    # No overlap for these new fixtures: preserve complete spans while meeting
    # original native per-window and per-pair evidence caps (no silent budget changes).
    for width in sorted(range(1000,8001),key=lambda v:(abs(v-4300),v)):
        windows=split_text(text,width,0)
        spans=[source_passages(w.text) for w in windows]
        if (len(windows)<=4 and all(1<=len(p)<=MAX_CANDIDATES for p in spans)
                and sum(len(p)+2 for p in spans)<=108
                and all(any(w.start+p.start<=c["char_start"]<c["char_end"]<=w.start+p.end
                            for w,ps in zip(windows,spans) for p in ps)
                        for values in labels.values() for c in values)):
            break
    else:
        raise ValueError("scale fixture cannot fit original complete audit envelope")
    doc_id=f"NEWS-STRESS-{size}"
    data={"documents":[{"id":doc_id,"text":text}],"requirements":requirements,
          "question_language":"zh","question_batch":20,"threshold":.8,
          "document_mode":"chunked","chunk_chars":width,"chunk_overlap":0,
          "evidence_mode":"shadow_audit","audit_max_windows":4,"audit_question_budget":108,
          "audit_negative_percent":100}
    gold={"document_id":doc_id,"sha256":hashlib.sha256(text.encode()).hexdigest(),"labels":labels}
    request_shards(data)
    return data,gold


def request_shards(data):
    """Benchmark only: split requirements into <=100 without changing public API limits."""
    requirements=data["requirements"]
    ids=[r["id"] for r in requirements]
    if not 1<=len(ids)<=200 or len(ids)!=len(set(ids)):
        raise ValueError("benchmark requires 1..200 distinct requirements")
    return [MatchRequest.model_validate({**data,"requirements":requirements[i:i+100]})
            for i in range(0,len(requirements),100)]


ADDITIVE=("requests","pairs","evaluated_window_pairs","evidence_requests_attempted",
          "evidence_questions_attempted","evidence_failed_pairs","evidence_incomplete_pairs",
          "evidence_negative_pairs_audited","evidence_negative_pairs_with_candidates")


def run_sharded(data,backend):
    shards=request_shards(data)
    started=perf_counter()
    rows=[match(req,backend,document_concurrency=1) for req in shards]
    if len(rows)==1:
        return rows[0]
    result=rows[0]
    # Same input document in every shard; merge only disjoint requirement results.
    for other in rows[1:]:
        for target,source in zip(result["results"],other["results"]):
            if target["document_id"]!=source["document_id"]:
                raise ValueError("shard document mismatch")
            target["decisions"].extend(source["decisions"])
            target["matched_requirements"]=sorted(set(target["matched_requirements"]+source["matched_requirements"]))
        for key in ADDITIVE:
            if key in result:
                result[key]+=other[key]
        if "model_usage" in result:
            merge_usage(result["model_usage"],other["model_usage"])
    result["elapsed_seconds"]=perf_counter()-started
    result["benchmark_request_shards"]=[len(req.requirements) for req in shards]
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    for size in (100,200):
        data,gold=fixture(size)
        write_report(a.out/f"dme-stress-{size}.json",data)
        write_report(a.out/f"dme-stress-{size}-gold.json",gold)
        print(f"Stress{size}: {len(data['documents'][0]['text'])} chars, {len(gold['labels'])} requirements")


if __name__=="__main__":
    main()
