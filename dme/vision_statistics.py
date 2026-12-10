"""Descriptive synthetic-fixture statistics; never a deployment/calibration policy."""
from __future__ import annotations

import itertools
import math
import random
import statistics
from collections import defaultdict

THRESHOLDS=(.1,.2,.3,.4,.5,.6,.7,.8,.9)
BOOTSTRAP_REPS=500
BOOTSTRAP_SEED=20261211


def ratio(a,b):
    return a/b if b else None


def wilson(success,total):
    """Nominal 95% Wilson interval, conditional on independent Bernoulli rows."""
    if not total:return None
    if not 0<=success<=total:raise ValueError("invalid binomial counts")
    z=1.959963984540054
    p=success/total
    den=1+z*z/total
    center=(p+z*z/(2*total))/den
    half=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/den
    return [max(0.,center-half),min(1.,center+half)]


def threshold_counts(rows,threshold):
    pos=sum(r["gold"]==1 for r in rows)
    neg=sum(r["gold"]==0 for r in rows)
    valid=[r for r in rows if r["gold"] is not None and r["score"] is not None]
    tp=sum(r["gold"]==1 and r["score"]>=threshold for r in valid)
    tn=sum(r["gold"]==0 and r["score"]<threshold for r in valid)
    fp=sum(r["gold"]==0 and r["score"]>=threshold for r in valid)
    fn=sum(r["gold"]==1 and r["score"]<threshold for r in valid)
    return {"threshold":threshold,"positive":pos,"negative":neg,"valid_labeled":len(valid),
            "missing_positive":pos-tp-fn,"missing_negative":neg-tn-fp,
            "tp":tp,"tn":tn,"fp":fp,"fn":fn,
            "accuracy_all":ratio(tp+tn,pos+neg),"precision_valid":ratio(tp,tp+fp),
            "recall_all_positives":ratio(tp,pos),"specificity_all_negatives":ratio(tn,neg),
            "f1_missing_positive_as_fn":ratio(2*tp,2*tp+fp+pos-tp)}


def first_round(rows):
    # A repeat is a repeated measurement, not a new independent scene.
    return [r for r in rows if r["repeat"]==1]


def describe(rows,questions,threshold):
    groups=defaultdict(list)
    for row in first_round(rows):
        groups[row["variant"]].append(row)
    variants={}
    for variant,group in sorted(groups.items()):
        per={}
        for q in questions:
            qrows=[r for r in group if r["question"]==q]
            keys=[r["scene_id"] for r in qrows]
            if len(keys)!=len(set(keys)):
                raise ValueError("duplicate scene within question and variant")
            counts=threshold_counts(qrows,threshold)
            counts["recall_nominal_wilson95"]=wilson(counts["tp"],counts["positive"])
            counts["specificity_nominal_wilson95"]=wilson(counts["tn"],counts["negative"])
            counts["high_confidence_false_positive_0_9"]=sum(
                r["gold"]==0 and r["score"] is not None and r["score"]>=.9 for r in qrows)
            counts["high_confidence_false_negative_0_1"]=sum(
                r["gold"]==1 and r["score"] is not None and r["score"]<=.1 for r in qrows)
            counts["unknown_gold"]=sum(r["gold"] is None for r in qrows)
            counts["threshold_sweep"]=[threshold_counts(qrows,t) for t in THRESHOLDS]
            per[q]=counts
        variants[variant]={"scene_count":len({r["scene_id"] for r in group}),"per_question":per}
    return {"scope":"first repeat only, separate variants, represented scenes only",
            "interval_scope":"nominal Wilson intervals assume independent scene rows; shared templates violate real-world independence",
            "threshold_scope":"descriptive in-sample sweep; no threshold selected or applied",
            "high_confidence_scope":"score >=0.9 for negative gold, <=0.1 for positive gold; independent of configured threshold",
            "variants":variants}


def scene_scores(rows):
    """Compact first-repeat scene observations for paired accuracy, with gold parity."""
    out={}
    for r in first_round(rows):
        key=(r["variant"],r["scene_id"])
        entry=out.setdefault(key,{"image_id":r["image_id"],"scenario":r["scenario"],
                                  "gold":{},"correct":0,"labeled":0})
        if (entry["image_id"]!=r["image_id"] or entry["scenario"]!=r["scenario"]
                or r["question"] in entry["gold"]):
            raise ValueError("duplicate or inconsistent scene")
        entry["gold"][r["question"]]=r["gold"]
        if r["gold"] is not None:
            entry["labeled"]+=1
            entry["correct"]+=r["score"] is not None and r["prediction"]==r["gold"]
    return out


def _quantile(values,q):
    values=sorted(values)
    i=(len(values)-1)*q
    low=math.floor(i);high=math.ceil(i)
    return values[low]+(values[high]-values[low])*(i-low)


def paired(a,b):
    """Equal scene weight, stratified scene bootstrap of B-A accuracy.

    Never pool variants or repeats. Require exact matched image/gold coverage.
    """
    if set(a)!=set(b):
        raise ValueError("paired scene coverage differs")
    groups=defaultdict(lambda:defaultdict(list))
    for key in sorted(a):
        left,right=a[key],b[key]
        if any(left[k]!=right[k] for k in ("image_id","scenario","gold","labeled")):
            raise ValueError("paired scene metadata/gold differs")
        if not left["labeled"]:continue
        groups[key[0]][left["scenario"]].append(
            (right["correct"]-left["correct"])/left["labeled"])
    result={}
    for variant,strata in sorted(groups.items()):
        chunks=[v for _,v in sorted(strata.items())]
        values=[x for chunk in chunks for x in chunk]
        n=len(values)
        # One observation in a stratum cannot estimate its within-stratum variation.
        interval=None
        if n>=20 and all(len(chunk)>=2 for chunk in chunks):
            rng=random.Random(BOOTSTRAP_SEED)
            samples=[sum(sum(rng.choices(chunk,k=len(chunk))) for chunk in chunks)/n
                     for _ in range(BOOTSTRAP_REPS)]
            interval=[_quantile(samples,.025),_quantile(samples,.975)]
        result[variant]={"matched_scenes":n,"stratum_sizes":{k:len(v) for k,v in sorted(strata.items())},
                         "mean_scene_accuracy_difference_b_minus_a":statistics.mean(values),
                         "b_better_scenes":sum(v>0 for v in values),
                         "a_better_scenes":sum(v<0 for v in values),
                         "tied_scenes":sum(v==0 for v in values),
                         "conditional_bootstrap95":interval,
                         "interval_status":"estimated" if interval is not None else "insufficient_within_stratum_samples"}
    return result


def compare(models,observations):
    results=[]
    for a,b in itertools.combinations(models,2):
        if a not in observations or b not in observations:
            results.append({"model_a":a,"model_b":b,"status":"ineligible_incomplete_or_unverified"})
            continue
        try:
            variants=paired(observations[a],observations[b])
        except ValueError:
            results.append({"model_a":a,"model_b":b,"status":"incompatible_scene_coverage"})
            continue
        results.append({"model_a":a,"model_b":b,"status":"compared","variants":variants})
    return {"scope":"within one benchmark plan, complete identity-verified models only; first repeat, variant-separated, equal scene weight",
            "bootstrap_reps":BOOTSTRAP_REPS,"seed":BOOTSTRAP_SEED,
            "limitations":["conditional on represented synthetic strata; no natural-scene population inference",
                           "shared templates may cause correlation beyond scene ID; intervals are descriptive",
                           "no multiplicity adjustment, statistical significance claim or automatic model selection"],
            "pairs":results}
