import pytest
from dme import vision_statistics as s


def row(scene,score,gold,*,variant="base",repeat=1,scenario="stratum"):
    return {"image_id":scene+"-"+variant,"scene_id":scene,"scenario":scenario,
            "variant":variant,"repeat":repeat,"question":"q","score":score,"gold":gold,
            "prediction":int(score>=.5) if score is not None else None}


def test_wilson_nonzero_width_at_perfect_score_and_empty():
    assert s.wilson(0,0) is None
    low,high=s.wilson(16,16)
    assert .80<low<.82 and high==pytest.approx(1)


def test_statistics_do_not_pool_repeats_variants_or_missing_gold():
    rows=[row("a",.95,0),row("b",.05,1),row("c",None,1),row("d",.9,None),
          row("a",.01,0,repeat=2),row("a",.9,1,variant="haze")]
    out=s.describe(rows,["q"],.5)
    base=out["variants"]["base"]["per_question"]["q"]
    assert base["positive"]==2 and base["negative"]==1 and base["unknown_gold"]==1
    assert base["missing_positive"]==1 and base["recall_all_positives"]==0
    assert base["high_confidence_false_positive_0_9"]==base["high_confidence_false_negative_0_1"]==1
    assert out["variants"]["haze"]["scene_count"]==1
    assert len(base["threshold_sweep"])==9
    assert base["threshold_sweep"][0]["threshold"]==.1


def test_paired_scene_bootstrap_deterministic_direction_and_strata():
    left=[];right=[]
    for i in range(40):
        key=str(i);scenario="x" if i<20 else "y"
        left.append(row(key,.1,1,scenario=scenario))
        right.append(row(key,.9 if i%2 else .1,1,scenario=scenario))
    a,b=s.scene_scores(left),s.scene_scores(right)
    first=s.paired(a,b)["base"]
    assert first==s.paired(a,b)["base"]
    assert first["matched_scenes"]==40 and first["b_better_scenes"]==20
    assert first["mean_scene_accuracy_difference_b_minus_a"]==.5
    lo,hi=first["conditional_bootstrap95"]
    assert 0<lo<.5<hi<1


def test_pair_small_stratum_suppresses_interval_and_missing_model_excluded():
    a=s.scene_scores([row("a",.2,1)])
    b=s.scene_scores([row("a",.9,1)])
    assert s.paired(a,b)["base"]["conditional_bootstrap95"] is None
    report=s.compare(["a","b","c"],{"a":a,"b":b})
    assert report["pairs"][0]["status"]=="compared"
    assert report["pairs"][1]["status"]=="ineligible_incomplete_or_unverified"


def test_pair_refuses_different_gold_or_coverage():
    a=s.scene_scores([row("a",.2,1)])
    for rows in ([row("a",.2,0)],[row("b",.2,1)]):
        with pytest.raises(ValueError):s.paired(a,s.scene_scores(rows))


def test_duplicate_scene_not_counted_as_independent():
    rows=[row("a",.1,0),row("a",.2,0)]
    with pytest.raises(ValueError):s.describe(rows,["q"],.5)
    with pytest.raises(ValueError):s.scene_scores(rows)
