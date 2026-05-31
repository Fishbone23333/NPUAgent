from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from agents.fixer import build_fix_plan
from benchmark.manifest import load_manifest
from benchmark.runner_results import import_runner_report, render_import_summary
from reporter.project_status import build_project_status, load_json_if_exists, render_project_status_report
from runtime.env_probe import probe_runtime_environment, render_environment_report
from scripts.analyze_failures import render_fix_report


DEFAULT_BENCH_DIR = ROOT / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run one cloud/NPU benchmark iteration and import results into the project workflow."
    )
    parser.add_argument("--team", default="rag_agent_repaired_iter")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--bench-dir", type=Path, default=DEFAULT_BENCH_DIR)
    parser.add_argument("--runner-script", type=Path, default=None)
    parser.add_argument("--runner-output-dir", type=Path, default=ROOT / "outputs" / "npu_runner_results")
    parser.add_argument("--runner-json", type=Path, default=None, help="Use an existing official runner JSON.")
    parser.add_argument("--skip-run", action="store_true", help="Skip official runner execution and import runner-json.")
    parser.add_argument("--require-npu", action="store_true", help="Abort before running when torch_npu/NPU is unavailable.")
    parser.add_argument("--rtol", type=float, default=1e-2)
    parser.add_argument("--atol", type=float, default=1e-2)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--num-trials", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--dry-run-smoke", action="store_true", help="Use 1 warmup, 1 iteration and 1 trial.")
    parser.add_argument("--env-json-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.json")
    parser.add_argument("--env-report-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.md")
    parser.add_argument("--metrics-output", type=Path, default=None)
    parser.add_argument("--runner-report-output", type=Path, default=None)
    parser.add_argument("--fix-plan-output", type=Path, default=None)
    parser.add_argument("--fix-report-output", type=Path, default=None)
    parser.add_argument("--asset-index", type=Path, default=ROOT / "data" / "asset_index.json")
    parser.add_argument("--project-status-json", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.json")
    parser.add_argument("--project-status-report", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.md")
    return parser.parse_args()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def runner_script_path(bench_dir: Path, runner_script: Path | None) -> Path:
    return runner_script or bench_dir / "tools" / "run_bench.py"


def build_run_bench_command(args: argparse.Namespace) -> list[str]:
    warmup = 1 if args.dry_run_smoke else args.warmup
    iterations = 1 if args.dry_run_smoke else args.iterations
    num_trials = 1 if args.dry_run_smoke else args.num_trials
    return [
        sys.executable,
        str(runner_script_path(args.bench_dir, args.runner_script)),
        str(args.submissions_dir),
        "--team",
        args.team,
        "--bench-dir",
        str(args.bench_dir),
        "--output",
        str(args.runner_output_dir),
        "--rtol",
        str(args.rtol),
        "--atol",
        str(args.atol),
        "--warmup",
        str(warmup),
        "--iterations",
        str(iterations),
        "--num-trials",
        str(num_trials),
        "--timeout",
        str(args.timeout),
    ]


def run_command(command: list[str]) -> dict[str, Any]:
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return {
        "command": command,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "status": "pass" if completed.returncode == 0 else "fail",
    }


def resolve_runner_json(args: argparse.Namespace) -> Path:
    return args.runner_json or args.runner_output_dir / f"{args.team}.json"


def run_npu_benchmark_iteration(args: argparse.Namespace) -> dict[str, Any]:
    environment = probe_runtime_environment()
    write_json(args.env_json_output, environment)
    write_text(args.env_report_output, render_environment_report(environment))

    if args.require_npu and not environment["ready_for_official_runner"]:
        return {
            "status": "blocked_missing_npu_environment",
            "environment": environment,
            "runner": {"status": "not_started"},
            "runner_json": str(resolve_runner_json(args)),
        }

    runner_result = {"status": "skipped_by_flag"}
    if not args.skip_run:
        runner_result = run_command(build_run_bench_command(args))
        if runner_result["status"] != "pass":
            return {
                "status": "runner_failed",
                "environment": environment,
                "runner": runner_result,
                "runner_json": str(resolve_runner_json(args)),
            }

    runner_json = resolve_runner_json(args)
    if not runner_json.exists():
        return {
            "status": "missing_runner_json",
            "environment": environment,
            "runner": runner_result,
            "runner_json": str(runner_json),
        }

    imported = import_runner_report(runner_json)
    metrics_output = args.metrics_output or ROOT / "outputs" / "metrics" / f"npu_{args.team}.json"
    runner_report_output = args.runner_report_output or ROOT / "outputs" / "reports" / f"npu_{args.team}.md"
    write_json(metrics_output, imported)
    write_text(runner_report_output, render_import_summary(imported))

    manifest = load_manifest(args.manifest)
    tasks_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    fix_plan = build_fix_plan(imported["candidate_results"], tasks_by_id)
    fix_plan_output = args.fix_plan_output or ROOT / "outputs" / "fixes" / f"npu_{args.team}_fix_plan.json"
    fix_report_output = args.fix_report_output or ROOT / "outputs" / "fixes" / f"npu_{args.team}_fix_plan.md"
    write_json(fix_plan_output, fix_plan)
    write_text(fix_report_output, render_fix_report(fix_plan))

    project_status = build_project_status(
        manifest=manifest,
        dry_run_metrics=load_json_if_exists(ROOT / "outputs" / "metrics" / "candidate_dry_run.json"),
        runner_metrics=imported,
        fix_plan=fix_plan,
        asset_index=load_json_if_exists(args.asset_index),
        submissions_dir=args.submissions_dir,
    )
    write_json(args.project_status_json, project_status)
    write_text(args.project_status_report, render_project_status_report(project_status))

    return {
        "status": "complete",
        "environment": environment,
        "runner": runner_result,
        "runner_json": str(runner_json),
        "metrics_output": str(metrics_output),
        "runner_report_output": str(runner_report_output),
        "fix_plan_output": str(fix_plan_output),
        "fix_report_output": str(fix_report_output),
        "project_status_json": str(args.project_status_json),
        "project_status_report": str(args.project_status_report),
        "npu_verified": project_status["npu_verified"],
    }


def main() -> int:
    args = parse_args()
    payload = run_npu_benchmark_iteration(args)
    print(f"status={payload['status']}")
    print(f"runner_json={payload['runner_json']}")
    if "metrics_output" in payload:
        print(f"metrics={payload['metrics_output']}")
        print(f"fix_plan={payload['fix_plan_output']}")
        print(f"project_status={payload['project_status_report']}")
        print(f"npu_verified={payload['npu_verified']}")
    if payload["status"] == "complete":
        return 0
    if payload["status"] == "blocked_missing_npu_environment":
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
