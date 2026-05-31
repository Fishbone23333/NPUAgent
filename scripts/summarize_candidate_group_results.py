from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.candidate_groups import (
    load_candidate_group_reports,
    render_candidate_group_summary,
    summarize_candidate_group,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarize candidate-team runner JSON files into task-level Pass@4.")
    parser.add_argument("--runner-dir", type=Path, default=ROOT / "outputs" / "npu_runner_results")
    parser.add_argument("--team-prefix", default="rag_agent")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="Write an empty summary even when runner JSON files are missing. Intended only for explicit dry-run setup.",
    )
    parser.add_argument("--metrics-output", type=Path, default=None)
    parser.add_argument("--report-output", type=Path, default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    reports = load_candidate_group_reports(
        args.runner_dir,
        team_prefix=args.team_prefix,
        candidate_count=args.candidate_count,
    )
    payload = summarize_candidate_group(reports)
    metrics_output = args.metrics_output or ROOT / "outputs" / "metrics" / f"{args.team_prefix}_candidate_group_summary.json"
    report_output = args.report_output or ROOT / "outputs" / "reports" / f"{args.team_prefix}_candidate_group_summary.md"

    if not args.allow_empty and (payload["task_count"] == 0 or payload["missing_teams"]):
        print(
            "Refusing to overwrite candidate group summary because runner results are incomplete. "
            f"runner_dir={args.runner_dir} task_count={payload['task_count']} "
            f"missing_teams={payload['missing_teams']}. "
            "Pass --allow-empty only for an intentional dry-run empty summary.",
            file=sys.stderr,
        )
        return 2

    metrics_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.parent.mkdir(parents=True, exist_ok=True)
    metrics_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_output.write_text(render_candidate_group_summary(payload), encoding="utf-8")

    print(f"Wrote candidate group metrics: {metrics_output}")
    print(f"Wrote candidate group report: {report_output}")
    print(f"task_count={payload['task_count']} Pass@4={payload['task_pass_at_4']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
