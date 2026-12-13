"""Operator-only sequential Kev/Clef benchmark; no automatic retry or deployment."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .benchmark import write_report
from .benchmark_connection import benchmark_endpoint
from .benchmark_config import parse_model

DEFAULTS = {
    "kev": ("kev:9b-bf16", "kev:9b-q8_0", "kev:9b-q4_K_M"),
    "clef": ("jmorgan/clef-flash:9b-bf16", "clef-flash:9b-q8_0",
             "jmorgan/clef-flash:9b-q4_K_M"),
}


def build_plan(endpoint, trusted, out, kev, clef):
    endpoint = benchmark_endpoint(endpoint, trusted_lan_http=trusted)
    stages = []
    for family, models, batches in (("kev", kev, "10,20,40"), ("clef", clef, "10,20")):
        models = tuple(models)
        if not 1 <= len(models) <= 3 or len(set(models)) != len(models):
            raise ValueError("select one to three distinct tags per family")
        args = ["--no-config", "--endpoint", endpoint]
        if trusted:
            args.append("--trusted-lan-http")
        for model in models:
            parse_model(f"{family}={model}")
            args.extend(("--model", f"{family}={model}"))
        args.extend(("--datasets", "40,100,200", "--quality-only",
                     "--quality-batches", batches, "--quality-repeat", "1",
                     "--compare-shared", "--case-workers", "2", "--gpu-monitor", "none",
                     "--out", str(out / family)))
        stages.append({"family": family, "models": list(models),
                       "planned_cases": len(models) * 3 * len(batches.split(",")) * 2,
                       "args": args})
    return stages


def terminal_status(directory, code, planned):
    """Never continue after an ambiguous child exit or incomplete persistence."""
    try:
        report = json.loads((directory / "matrix.json").read_text(encoding="utf-8"))
        status = report["run_status"]
        rows = report["cases"]
        if not isinstance(rows, list) or report["planned_cases"] != planned:
            return "abnormal"
        if code == 0 and status == "completed" and len(rows) == planned and all(
                r["status"] == "completed" for r in rows):
            return "completed"
        if code == 2 and status == "failed":
            return "failed"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return "abnormal"


def run_suite(out, stages, *, runner=subprocess.run, writer=write_report):
    out.mkdir(parents=True, exist_ok=False)
    report = {"status": "running", "stages": [
        {"family": s["family"], "models": s["models"], "planned_cases": s["planned_cases"],
         "status": "pending", "exit_code": None} for s in stages],
        "limitations": ["sequential model families, two logical lanes per family",
                        "no GPU placement claim, no automatic retries or resume",
                        "abnormal exit or interruption stops subsequent stages",
                        "verify remote requests drained before a new experiment"]}
    path = out / "suite.json"
    current_row = None
    try:
        writer(path, report)
        for stage, row in zip(stages, report["stages"]):
            current_row = row
            row["status"] = "running"
            writer(path, report)
            try:
                result = runner([sys.executable, "-m", "dme.native_matrix", *stage["args"]],
                                check=False)
                row["exit_code"] = result.returncode
                row["status"] = terminal_status(out / stage["family"], result.returncode,
                                                stage["planned_cases"])
            except OSError:
                row["status"] = "abnormal"
            if row["status"] == "abnormal":
                report["status"] = "abnormal"
                writer(path, report)
                return 1
            writer(path, report)
        current_row = None
        report["status"] = ("completed" if all(r["status"] == "completed"
                                              for r in report["stages"]) else "failed")
        writer(path, report)
        return 0 if report["status"] == "completed" else 2
    except KeyboardInterrupt:
        if current_row is not None and current_row["status"] == "running":
            current_row["status"] = "interrupted"
        report["status"] = "interrupted"
        writer(path, report)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--trusted-lan-http", action="store_true")
    parser.add_argument("--out", required=True, type=Path, help="new suite output directory")
    parser.add_argument("--kev-model", action="append", help="override Kev tags; repeat up to 3")
    parser.add_argument("--clef-model", action="append", help="override Clef tags; repeat up to 3")
    parser.add_argument("--plan-only", action="store_true", help="offline; no output or inference")
    args = parser.parse_args(argv)
    try:
        stages = build_plan(args.endpoint, args.trusted_lan_http, args.out,
                            args.kev_model or DEFAULTS["kev"], args.clef_model or DEFAULTS["clef"])
    except (ValueError, argparse.ArgumentTypeError) as exc:
        parser.error(str(exc))
    if args.plan_only:
        # Do not persist the endpoint or print commands containing it.
        print(json.dumps([{k: v for k, v in s.items() if k != "args"} for s in stages], indent=2))
        return 0
    try:
        return run_suite(args.out, stages)
    except KeyboardInterrupt:
        return 130
    except OSError:
        print("Suite output could not be created or persisted; inspect local files.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
