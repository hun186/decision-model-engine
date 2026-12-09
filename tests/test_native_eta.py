from dme import native_eta as eta

A=("kev-systemone","kev:test","Stress40",10)
B=("kev-systemone","kev:test","Stress40",20)
C=("clef-systemone","clef:test","Stress40",10)
D=("kev-systemone","kev:test","Stress100",10)


def test_dual_slots_and_sequential_model_groups():
    out=eta.forecast([A,B,C],2,{A:[100,120],B:[80],C:[60]},set(),{},0)
    assert out["estimated_remaining_seconds"]==170
    assert out["exact_history_lanes"]==3


def test_active_elapsed_reduces_eta_without_counting_reused_work():
    out=eta.forecast([A,B,C],2,{A:[100],B:[80],C:[60]},{C},{A:20},50)
    assert out["estimated_remaining_seconds"]==80
    assert out["remaining_lanes"]==2


def test_cold_start_and_other_dataset_do_not_invent_eta():
    out=eta.forecast([A,B,D],2,{A:[100]},set(),{},0)
    assert out["estimated_remaining_seconds"] is None
    assert out["unknown_lanes"]==1 and out["same_model_dataset_fallback_lanes"]==1


def test_same_model_dataset_other_batch_is_labelled_fallback():
    out=eta.forecast([A,B],2,{A:[100]},{A},{},0)
    assert out["estimated_remaining_seconds"]==100
    assert out["same_model_dataset_fallback_lanes"]==1


def test_overdue_active_lane_never_predicts_zero():
    out=eta.forecast([A],2,{A:[100]},set(),{A:0},101)
    assert out["estimated_remaining_seconds"] is None and out["overdue_lanes"]==1


def test_finished_and_bad_samples():
    assert eta.forecast([A],2,{}, {A},{},0)["estimated_remaining_seconds"]==0
    assert eta.forecast([A],2,{A:[True,float("nan"),-1]},set(),{},0)["unknown_lanes"]==1
