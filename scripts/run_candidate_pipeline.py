from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest
from pipeline.dry_run import dry_run_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the current candidate workflow.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--metrics-output", type=Path, default=ROOT / "outputs" / "metrics" / "candidate_dry_run.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "candidate_dry_run.md")
    return parser.parse_args()


def render_report(payload: dict) -> str:
    summary = payload["overall_summary"]
    lines = [
        "# Candidate Pipeline Dry Run",
        "",
        "This report validates the workflow wiring before AKG/NPU execution is connected.",
        "",
        f"- tasks: {payload['task_count']}",
        f"- candidates: {payload['candidate_count']}",
        f"- Pass@1: {summary['pass_at_1']:.2f}",
        f"- Pass@4: {summary['pass_at_4']:.2f}",
        f"- fast_1.0: {summary['fast_1_0']:.2f}",
        f"- fast_1.1: {summary['fast_1_1']:.2f}",
        f"- fast_1.2: {summary['fast_1_2']:.2f}",
        "",
        "## Per Task",
        "",
    ]
    for item in payload["task_results"]:
        task_summary = item["summary"]
        lines.extend(
            [
                f"### {item['benchmark_id']}",
                "",
                f"- tier: {item['tier']}",
                f"- op_type: {item['op_type']}",
                f"- Pass@1: {task_summary['pass_at_1']:.2f}",
                f"- Pass@4: {task_summary['pass_at_4']:.2f}",
                f"- fast_1.0: {task_summary['fast_1_0']:.2f}",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    payload = dry_run_manifest(manifest, candidate_count=args.candidate_count)

    args.metrics_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.metrics_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_report(payload), encoding="utf-8")

    print(f"Wrote metrics: {args.metrics_output}")
    print(f"Wrote report: {args.report_output}")
    print(f"tasks={payload['task_count']} candidates={payload['candidate_count']}")
    print(f"Pass@4={payload['overall_summary']['pass_at_4']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

