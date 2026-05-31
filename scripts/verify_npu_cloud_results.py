from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_results import build_cloud_result_verification, load_json_if_exists, render_cloud_result_verification


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify whether returned Ascend NPU runner results are strong enough for competition metrics."
    )
    parser.add_argument("--team-prefix", default="rag_agent")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--runner-dir", type=Path, default=ROOT / "outputs" / "npu_runner_results")
    parser.add_argument("--environment", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.json")
    parser.add_argument(
        "--min-task-count",
        type=int,
        default=6,
        help="Minimum task count required before accepting results for the current P0 gate.",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_result_verification.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_result_verification.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_cloud_result_verification(
        environment=load_json_if_exists(args.environment),
        runner_dir=args.runner_dir,
        team_prefix=args.team_prefix,
        candidate_count=args.candidate_count,
        min_task_count=args.min_task_count,
    )

    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_cloud_result_verification(payload), encoding="utf-8")

    print(f"status={payload['status']}")
    print(f"accepted_for_competition_metrics={payload['accepted_for_competition_metrics']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    print(f"open_final_gates={len(payload['final_gates_open'])}")
    return 0 if payload["accepted_for_competition_metrics"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
