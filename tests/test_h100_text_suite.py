import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from dme.h100_text_suite import DEFAULTS, build_plan, main, run_suite


def plan(out):
    return build_plan("192.168.1.20:11434", True, out, DEFAULTS["kev"], DEFAULTS["clef"])


def fake_runner(out, stages, outcomes, calls):
    def run(cmd, *, check):
        stage = stages[len(calls)]
        calls.append(stage["family"])
        assert not check
        assert cmd[1:3] == ["-m", "dme.native_matrix"]
        assert cmd[3:] == stage["args"]
        code, status = outcomes[len(calls)-1]
        if status is not None:
            directory = out / stage["family"]
            directory.mkdir()
            count = stage["planned_cases"]
            (directory / "matrix.json").write_text(json.dumps({
                "run_status": status, "planned_cases": count,
                "cases": [{"status": "completed"}] * count if status == "completed" else []
            }), encoding="utf-8")
        return SimpleNamespace(returncode=code)
    return run


def test_plan_is_offline_and_family_specific(tmp_path, capsys):
    out = tmp_path / "new"
    stages = plan(out)
    assert [s["planned_cases"] for s in stages] == [54, 36]
    for stage, batches in zip(stages, ("10,20,40", "10,20")):
        args = stage["args"]
        assert args[args.index("--quality-batches")+1] == batches
        assert args[args.index("--case-workers")+1] == "2"
        assert args[args.index("--gpu-monitor")+1] == "none"
        assert "--no-config" in args and "--compare-shared" in args
    assert main(["--endpoint", "192.168.1.20:11434", "--trusted-lan-http",
                 "--out", str(out), "--plan-only"]) == 0
    assert not out.exists()
    assert "192.168.1.20" not in capsys.readouterr().out


def test_endpoint_and_duplicate_tags_rejected(tmp_path):
    with pytest.raises(ValueError):
        build_plan("http://8.8.8.8:11434", True, tmp_path, DEFAULTS["kev"], DEFAULTS["clef"])
    with pytest.raises(ValueError):
        build_plan("127.0.0.1:11434", False, tmp_path, ["a", "a"], DEFAULTS["clef"])


@pytest.mark.parametrize("first, expected, calls_expected", [
    ((0, "completed"), 0, ["kev", "clef"]),
    ((2, "failed"), 2, ["kev", "clef"]),
    ((2, None), 1, ["kev"]),
    ((1, "failed"), 1, ["kev"]),
    ((0, "running"), 1, ["kev"]),
    ((130, "interrupted"), 1, ["kev"]),
])
def test_sequence_and_status(tmp_path, first, expected, calls_expected):
    out = tmp_path / "new"
    stages = plan(out)
    calls = []
    runner = fake_runner(out, stages, [first, (0, "completed")], calls)
    assert run_suite(out, stages, runner=runner) == expected
    assert calls == calls_expected
    state = json.loads((out / "suite.json").read_text())
    assert state["status"] == {0: "completed", 1: "abnormal", 2: "failed"}[expected]
    if len(calls) == 1:
        assert state["stages"][1]["status"] == "pending"
    with pytest.raises(FileExistsError):
        run_suite(out, stages, runner=runner)


def test_interrupted_does_not_dispatch_next(tmp_path):
    out = tmp_path / "new"
    calls = []
    def interrupted(*args, **kwargs):
        calls.append(1)
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        run_suite(out, plan(out), runner=interrupted)
    assert calls == [1]
    state = json.loads((out / "suite.json").read_text())
    assert state["status"] == "interrupted"
    assert state["stages"][0]["status"] == "interrupted"
    assert state["stages"][1]["status"] == "pending"


@pytest.mark.parametrize("interrupt_at, expected_stages, expected_calls", [
    (1, [("pending", None), ("pending", None)], []),
    (2, [("interrupted", None), ("pending", None)], []),
    (3, [("completed", 0), ("pending", None)], ["kev"]),
    (4, [("completed", 0), ("interrupted", None)], ["kev"]),
    (5, [("completed", 0), ("completed", 0)], ["kev", "clef"]),
    (6, [("completed", 0), ("completed", 0)], ["kev", "clef"]),
])
def test_interrupted_during_checkpoint_persists_terminal_status(
        tmp_path, interrupt_at, expected_stages, expected_calls):
    from dme.benchmark import write_report
    out = tmp_path / "new"
    stages = plan(out)
    calls = []
    runner = fake_runner(out, stages, [(0, "completed"), (0, "completed")], calls)
    writes = 0

    def interrupting_writer(path, report):
        nonlocal writes
        writes += 1
        if writes == interrupt_at:
            raise KeyboardInterrupt
        write_report(path, report)

    with pytest.raises(KeyboardInterrupt):
        run_suite(out, stages, runner=runner, writer=interrupting_writer)

    assert calls == expected_calls
    state = json.loads((out / "suite.json").read_text())
    assert state["status"] == "interrupted"
    assert [(s["status"], s["exit_code"]) for s in state["stages"]] == expected_stages

