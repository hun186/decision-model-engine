from dme.parallel_benchmark import run_matrix


def test_matrix_counts_and_unavailable_widths():
    data = {"documents": [{"id": "d1", "text": "yes"}, {"id": "d2", "text": "no"}],
            "requirements": [{"id": "r", "title": "test",
                              "aspects": [{"id": "a", "focus": "a"}, {"id": "b", "focus": "b"}]}]}
    gold = {"d1": {"r": ["a", "b"]}, "d2": {}}

    class Backend:
        name = "fake"
        model = "fake"
        max_questions = 2
        supports_parallel_documents = True
        def predict(self, state, questions):
            return {k: .95 if state == "yes" else .05 for k in questions}

    report = run_matrix(data, gold, Backend(), [1, 2, 4], [1, 2, 5])
    assert len(report) == 9
    done = [r for r in report if r["status"] == "completed"]
    assert len(done) == 4
    assert all(r["metrics"]["f1"] == 1 and r["agreement_to_serial"] == 1 for r in done)
    assert all(r["document_service_p95_seconds"] >= 0 for r in done)
    assert sum(r["status"] == "unsupported_fixture_width" for r in report) == 5
    assert done[0]["requests"] == 4 and done[1]["requests"] == 2
