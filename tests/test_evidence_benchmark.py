from dme.evidence_benchmark import run


class Fake:
    name="fake"
    model="fake"
    max_questions=100
    def predict(self,state,questions):
        return dict.fromkeys(questions,.95)
    def predict_typed(self,state,questions):
        answers={}
        for k,q in questions.items():
            if q["type"]=="choice":
                keys=list(q["criteria"])
                answers[k]={"type":"choice","choice":keys[0],"confidence":1.,
                            "probabilities":{x:float(x==keys[0]) for x in keys}}
            else:
                answers[k]={"type":"noul","noul":.95}
        return answers


def test_comparison_report_has_independent_metrics_and_cost():
    reports=[]
    r=run(Fake(),repeat=1,save=lambda x:reports.append(len(x["cases"])))
    assert reports==[1,2,3,4]
    assert r["synthetic_only"] is True
    assert len(r["fixture_sha256"])==64
    assert all(x["status"]=="completed" for x in r["cases"])
    assert all(x["verdict_agreement_to_repeat_baseline"]==1 for x in r["cases"])
    assert r["cases"][0]["evidence_questions_attempted"]==0
    assert r["cases"][1]["evidence_questions_attempted"]>0
    assert r["cases"][3]["evidence_incomplete_pairs"]>0


def test_failed_backend_records_failure_without_upstream_body():
    class Broken(Fake):
        def predict(self,state,questions):
            raise RuntimeError("private-body")
    r=run(Broken())
    assert all(x["status"]=="failed" and x["error_type"]=="RuntimeError" for x in r["cases"])
    assert "private-body" not in str(r)


def test_extended_suite_comparisons_keep_budgets_and_baseline():
    r=run(Fake(),batch=10,suite="extended")
    rows={x["strategy"]:x for x in r["cases"]}
    assert list(rows)==["baseline","top_window","audit_2","audit_4",
                        "grouped_2","grouped_4","shared_2","shared_4"]
    assert all(x["status"]=="completed" for x in rows.values())
    assert all(x["max_abs_score_delta_to_repeat_baseline"]==0 for x in rows.values())
    for n in (2,4):
        independent=rows[f"audit_{n}"]
        shared=rows[f"shared_{n}"]
        grouped=rows[f"grouped_{n}"]
        assert shared["options"]["audit_question_budget"]==independent["options"]["audit_question_budget"]
        assert grouped["options"]["audit_question_budget"]==independent["options"]["audit_question_budget"]
        assert shared["evidence_questions_attempted"]==independent["evidence_questions_attempted"]
        assert shared["requests"]<=independent["requests"]
        assert shared["passage_metrics"]==independent["passage_metrics"]
        assert grouped["evidence_questions_attempted"]>independent["evidence_questions_attempted"]


def test_recovery_suite_reports_within_run_gain_cost_and_early_stop():
    class Suppressed(Fake):
        def predict_typed(self,state,questions):
            out=super().predict_typed(state,questions)
            if "target" not in state:
                for k in questions:
                    if k.split("_",1)[-1]=="overall":
                        out[k]["noul"]=.7
            return out
    rows={x["strategy"]:x for x in run(Suppressed(),suite="recovery")["cases"]}
    assert len(rows)==11
    control=rows["shared_4"]
    assert control["recovery_questions_attempted"]==0
    assert control["new_gold_chars_per_recovery_question"] is None
    for budget in (2,6,12):
        row=rows[f"shared_recovery_{budget}"]
        assert row["status"]=="completed"
        assert row["options"]["recovery_question_budget"]==budget
        assert row["recovery_questions_attempted"]>0
        assert row["recovery_questions_attempted"]==2*row["recovery_candidate_pairs"]
        assert row["evidence_questions_attempted"]-row["recovery_questions_attempted"]==control["evidence_questions_attempted"]
        assert row["recovery_gain"]["initial"]==control["passage_metrics"]
        assert row["recovery_gain"]["new_predicted_chars"]>0
        assert row["max_abs_score_delta_to_repeat_baseline"]==0
        assert row["recovery_gain"]["new_negative_pairs_with_evidence"]>0


def test_recovery_failure_is_observable_without_upstream_details():
    class FailingRecovery(Fake):
        def predict_typed(self,state,questions):
            if "target" in state:
                raise RuntimeError("private upstream")
            out=super().predict_typed(state,questions)
            for k in questions:
                if k.split("_",1)[-1]=="overall":
                    out[k]["noul"]=.7
            return out
    rows=run(FailingRecovery(),suite="recovery")["cases"]
    assert all(x["recovery_failed_pairs"]>0 for x in rows[-3:])
    assert all(x["recovery_gain"]["new_predicted_chars"]==0 for x in rows[-3:])
    assert "private upstream" not in str(rows)


def test_joint_suite_preserves_grouped_work_and_adds_recovery_controls():
    rows={x["strategy"]:x for x in run(Fake(),suite="joint")["cases"]}
    assert len(rows)==16
    for n in (2,4):
        grouped,joint=rows[f"grouped_{n}"],rows[f"joint_{n}"]
        assert grouped["status"]==joint["status"]=="completed"
        assert grouped["passage_metrics"]==joint["passage_metrics"]
        assert joint["evidence_questions_attempted"]==grouped["evidence_questions_attempted"]
        assert joint["evidence_requests_attempted"]<=grouped["evidence_requests_attempted"]
        assert joint["evidence_incomplete_pairs"]==grouped["evidence_incomplete_pairs"]
    for n in (2,6,12):
        row=rows[f"joint_recovery_{n}"]
        assert row["status"]=="completed"
        assert row["options"]["recovery_question_budget"]==n
        assert row["recovery_gain"]["initial"]==rows["joint_4"]["passage_metrics"]
        assert row["max_abs_score_delta_to_repeat_baseline"]==0
        assert row["recovery_failed_pairs"]==0
