from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest
from reporter.project_status import build_project_status, load_json_if_exists, render_project_status_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the project status report for the competition workflow.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--dry-run-metrics", type=Path, default=ROOT / "outputs" / "metrics" / "candidate_dry_run.json")
    parser.add_argument(
        "--runner-metrics",
        type=Path,
        default=ROOT / "outputs" / "metrics" / "imported_runner_runner_report_sample.json",
    )
    parser.add_argument(
        "--fix-plan",
        type=Path,
        default=ROOT / "outputs" / "fixes" / "imported_runner_runner_report_sample_fix_plan.json",
    )
    parser.add_argument("--asset-index", type=Path, default=ROOT / "data" / "asset_index.json")
    parser.add_argument(
        "--candidate-group-metrics",
        type=Path,
        default=ROOT / "outputs" / "metrics" / "rag_agent_candidate_group_summary.json",
    )
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--metrics-output", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.md")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    payload = build_project_status(
        manifest=manifest,
        dry_run_metrics=load_json_if_exists(args.dry_run_metrics),
        runner_metrics=load_json_if_exists(args.runner_metrics),
        fix_plan=load_json_if_exists(args.fix_plan),
        asset_index=load_json_if_exists(args.asset_index),
        submissions_dir=args.submissions_dir,
        candidate_group_metrics=load_json_if_exists(args.candidate_group_metrics),
    )

    args.metrics_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.metrics_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_project_status_report(payload), encoding="utf-8")

    print(f"Wrote project status metrics: {args.metrics_output}")
    print(f"Wrote project status report: {args.report_output}")
    print(f"tasks={payload['manifest']['task_count']} npu_verified={payload['npu_verified']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
