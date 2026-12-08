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
