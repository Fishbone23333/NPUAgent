from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from benchmark.candidate_groups import (
    candidate_team_name,
    load_candidate_group_reports,
    render_candidate_group_summary,
    summarize_candidate_group,
)
from scripts.run_npu_benchmark_iteration import DEFAULT_BENCH_DIR, run_npu_benchmark_iteration


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run or import a full candidate group and summarize task-level Pass@4."
    )
    parser.add_argument("--team-prefix", default="rag_agent")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--bench-dir", type=Path, default=DEFAULT_BENCH_DIR)
    parser.add_argument("--runner-script", type=Path, default=None)
    parser.add_argument("--runner-output-dir", type=Path, default=ROOT / "outputs" / "npu_runner_results")
    parser.add_argument(
        "--runner-json-dir",
        type=Path,
        default=None,
        help="Directory containing existing <team>.json files when --skip-run is used.",
    )
    parser.add_argument("--skip-run", action="store_true")
    parser.add_argument("--require-npu", action="store_true")
    parser.add_argument("--rtol", type=float, default=1e-2)
    parser.add_argument("--atol", type=float, default=1e-2)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--num-trials", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--dry-run-smoke", action="store_true")
    parser.add_argument("--asset-index", type=Path, default=ROOT / "data" / "asset_index.json")
    parser.add_argument("--env-json-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.json")
    parser.add_argument("--env-report-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.md")
    parser.add_argument("--iteration-output", type=Path, default=None)
    parser.add_argument("--group-metrics-output", type=Path, default=None)
    parser.add_argument("--group-report-output", type=Path, default=None)
    parser.add_argument("--stop-on-failure", action="store_true")
    return parser.parse_args()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def runner_json_for_team(args: argparse.Namespace, team: str) -> Path | None:
    if not args.skip_run:
        return None
    base_dir = args.runner_json_dir or args.runner_output_dir
    return base_dir / f"{team}.json"


def make_single_team_args(args: argparse.Namespace, team: str) -> argparse.Namespace:
    return argparse.Namespace(
        team=team,
        manifest=args.manifest,
        submissions_dir=args.submissions_dir,
        bench_dir=args.bench_dir,
        runner_script=args.runner_script,
        runner_output_dir=args.runner_output_dir,
        runner_json=runner_json_for_team(args, team),
        skip_run=args.skip_run,
        require_npu=args.require_npu,
        rtol=args.rtol,
        atol=args.atol,
        warmup=args.warmup,
        iterations=args.iterations,
        num_trials=args.num_trials,
        timeout=args.timeout,
        dry_run_smoke=args.dry_run_smoke,
        env_json_output=args.env_json_output,
        env_report_output=args.env_report_output,
        metrics_output=ROOT / "outputs" / "metrics" / f"npu_{team}.json",
        runner_report_output=ROOT / "outputs" / "reports" / f"npu_{team}.md",
        fix_plan_output=ROOT / "outputs" / "fixes" / f"npu_{team}_fix_plan.json",
        fix_report_output=ROOT / "outputs" / "fixes" / f"npu_{team}_fix_plan.md",
        asset_index=args.asset_index,
        project_status_json=ROOT / "outputs" / "reports" / "project_status_report.json",
        project_status_report=ROOT / "outputs" / "reports" / "project_status_report.md",
    )


def summary_runner_dir(args: argparse.Namespace) -> Path:
    if args.skip_run and args.runner_json_dir is not None:
        return args.runner_json_dir
    return args.runner_output_dir


def run_candidate_group_benchmark_iteration(args: argparse.Namespace) -> dict[str, Any]:
    team_results: list[dict[str, Any]] = []
    for index in range(1, args.candidate_count + 1):
        team = candidate_team_name(args.team_prefix, index)
        result = run_npu_benchmark_iteration(make_single_team_args(args, team))
        team_results.append({"team": team, **result})
        if args.stop_on_failure and result["status"] != "complete":
            break

    reports = load_candidate_group_reports(
        summary_runner_dir(args),
        team_prefix=args.team_prefix,
        candidate_count=args.candidate_count,
    )
    group_summary = summarize_candidate_group(reports)

    group_metrics_output = (
        args.group_metrics_output
        or ROOT / "outputs" / "metrics" / f"{args.team_prefix}_candidate_group_summary.json"
    )
    group_report_output = (
        args.group_report_output
        or ROOT / "outputs" / "reports" / f"{args.team_prefix}_candidate_group_summary.md"
    )
    write_json(group_metrics_output, group_summary)
    write_text(group_report_output, render_candidate_group_summary(group_summary))

    complete = all(item["status"] == "complete" for item in team_results)
    payload = {
        "status": "complete" if complete else "partial",
        "team_prefix": args.team_prefix,
        "candidate_count": args.candidate_count,
        "team_results": team_results,
        "summary_runner_dir": str(summary_runner_dir(args)),
        "group_metrics_output": str(group_metrics_output),
        "group_report_output": str(group_report_output),
        "task_pass_at_4": group_summary["task_pass_at_4"],
        "task_fast_1_0": group_summary["task_fast_1_0"],
        "missing_teams": group_summary["missing_teams"],
    }

    iteration_output = (
        args.iteration_output
        or ROOT / "outputs" / "metrics" / f"{args.team_prefix}_candidate_group_iteration.json"
    )
    write_json(iteration_output, payload)
    payload["iteration_output"] = str(iteration_output)
    return payload


def main() -> int:
    args = parse_args()
    payload = run_candidate_group_benchmark_iteration(args)
    print(f"status={payload['status']}")
    print(f"team_prefix={payload['team_prefix']} candidate_count={payload['candidate_count']}")
    print(f"group_metrics={payload['group_metrics_output']}")
    print(f"group_report={payload['group_report_output']}")
    print(f"task_pass_at_4={payload['task_pass_at_4']:.2f}")
    print(f"missing_teams={payload['missing_teams']}")
    return 0 if payload["status"] == "complete" and not payload["missing_teams"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
