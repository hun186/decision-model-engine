"""Compare E against its exact D source; no inference or gold transmission."""
import argparse
import hashlib
import json
from pathlib import Path

from evaluate_stress import evaluate, intersect, union, length, ratio


def compare(data,gold,source,refined,*,source_sha256):
    if (source.get("strategy")!="D" or refined.get("strategy")!="E"
            or refined.get("source_result_sha256")!=source_sha256
            or refined.get("source_evidence_mode")!=source.get("evidence_mode")
            or refined.get("input_sha256")!=source.get("input_sha256")
            or refined.get("requested_model")!=source.get("requested_model")):
        raise ValueError("refinement/source provenance mismatch")
    # E's evaluator may be installed separately during review. Do not mislabel unrequested evidence.
    if refined.get("evidence_mode")!="categorical_local":
        raise ValueError("expected local evidence mode")
    before=evaluate(data,gold,source)
    after=evaluate(data,gold,refined)
    if not before["evidence"]["requested"] or not after["evidence"]["requested"]:
        raise ValueError("common evaluator does not recognize evidence modes")
    if before["classification"]!=after["classification"]:
        raise ValueError("classification changed")
    lost_gold=lost_non_gold=removed_candidates=0
    by_pair=[]
    for a,b in zip(source["results"][0]["decisions"],refined["results"][0]["decisions"]):
        if any(a[k]!=b[k] for k in ("requirement_id","aspect_id","status","score","window_decisions")):
            raise ValueError("source decision mismatch")
        if a["passage_evidence"]!=b.get("source_passage_evidence"):
            raise ValueError("source evidence trace mismatch")
        rid=a["requirement_id"]
        original={(c["char_start"],c["char_end"]) for c in a["passage_evidence"]["evidence_candidates"]}
        retained={(c["char_start"],c["char_end"]) for c in b["passage_evidence"]["evidence_candidates"]}
        if not retained<=original:
            raise ValueError("refinement introduced new evidence")
        old,new=union(original),union(retained)
        g=union((c["char_start"],c["char_end"]) for c in gold["labels"][rid])
        removed=length(old)-length(new)
        removed_gold=intersect(old,g)-intersect(new,g)
        lost_gold+=removed_gold
        lost_non_gold+=removed-removed_gold
        removed_candidates+=len(original-retained)
        by_pair.append({"id":rid,"source_candidates":len(original),"retained_candidates":len(retained),
                        "removed_gold_chars":removed_gold,"removed_non_gold_chars":removed-removed_gold})
    a,b=before["evidence"],after["evidence"]
    return {"source":before,"refined":after,"removed_candidates":removed_candidates,
            "removed_gold_chars":lost_gold,"removed_non_gold_chars":lost_non_gold,
            "removed_char_precision_non_gold":ratio(lost_non_gold,lost_gold+lost_non_gold),
            "gold_overlap_retention":ratio(b["overlap_chars"],a["overlap_chars"]),
            "evidence_f1_delta":b["character_f1"]-a["character_f1"],
            "incremental_cost":refined["local_cost"],"source_cost":refined["source_cost"],
            "local_candidate_counts":refined["local_candidate_counts"],
            "incomplete_pairs":refined["evidence_incomplete_pairs"],"by_pair":by_pair,
            "limitations":["fixed synthetic fixture; removal precision is not independent validation",
                           "candidate-only refinement cannot recover missing gold",
                           "pipeline times are measured in separate runs; local_cost is incremental"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--refined",required=True,type=Path)
    p.add_argument("--input",type=Path,default=Path("dme-stress-40.json"))
    p.add_argument("--gold",type=Path,default=Path("dme-stress-40-gold.json"))
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    if a.out.resolve() in {x.resolve() for x in (a.source,a.refined,a.input,a.gold)}:
        p.error("output must differ from inputs")
    raw=a.source.read_bytes()
    input_raw=a.input.read_bytes()
    source=json.loads(raw.decode("utf-8-sig"))
    if source.get("input_sha256")!=hashlib.sha256(input_raw).hexdigest():
        raise ValueError("input file fingerprint mismatch")
    result=compare(json.loads(input_raw.decode("utf-8-sig")),
        json.loads(a.gold.read_text(encoding="utf-8-sig")),source,
        json.loads(a.refined.read_text(encoding="utf-8-sig")),
        source_sha256=hashlib.sha256(raw).hexdigest())
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("source","refined","by_pair")},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
