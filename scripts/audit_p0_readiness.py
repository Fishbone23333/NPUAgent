from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest
from runtime.p0_readiness import build_p0_readiness, render_p0_readiness_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit local P0 candidate-group readiness before Ascend NPU runner.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--team-prefix", action="append", default=None)
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--p0-task", action="append", default=None)
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "p0_readiness.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "p0_readiness.md")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_p0_readiness(
        manifest=load_manifest(args.manifest),
        submissions_dir=args.submissions_dir,
        team_prefixes=args.team_prefix,
        candidate_count=args.candidate_count,
        p0_task_ids=args.p0_task,
    )
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_p0_readiness_report(payload), encoding="utf-8")

    print(f"status={payload['status']}")
    print(f"ready={payload['ready']}")
    print(f"ready_team_count={payload['ready_team_count']} team_count={payload['team_count']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
