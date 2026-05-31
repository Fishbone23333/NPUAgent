from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest
from reporter.benchmark_coverage import (
    build_benchmark_coverage_report,
    load_json_if_exists,
    render_benchmark_coverage_markdown,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Report static Benchmark generation coverage for candidate groups.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument(
        "--candidate-group-metadata",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "rag_agent_candidate_group.json",
    )
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--team-prefix", default="rag_agent")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "benchmark_generation_coverage.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "benchmark_generation_coverage.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_benchmark_coverage_report(
        manifest=load_manifest(args.manifest),
        candidate_group_metadata=load_json_if_exists(args.candidate_group_metadata),
        submissions_dir=args.submissions_dir,
        team_prefix=args.team_prefix,
        candidate_count=args.candidate_count,
    )
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_benchmark_coverage_markdown(payload), encoding="utf-8")
    print(f"status={payload['status']}")
    print(f"coverage_ready={payload['coverage_ready']}")
    print(f"manifest_task_count={payload['manifest_task_count']}")
    print(f"template_covered_count={payload['template_covered_count']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["coverage_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
