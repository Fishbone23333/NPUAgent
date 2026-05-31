from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from agents.fixer import build_fix_plan
from benchmark.manifest import load_manifest
from benchmark.runner_results import import_runner_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze failed candidates and generate a repair plan.")
    parser.add_argument("input_json", type=Path, help="Imported candidate metrics JSON or raw official runner JSON.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=None)
    return parser.parse_args()


def load_candidate_payload(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    if "candidate_results" in payload:
        return payload
    if "cases" in payload:
        return import_runner_report(path)
    raise ValueError("Input JSON must contain either candidate_results or official runner cases.")


def render_fix_report(plan: dict) -> str:
    lines = [
        "# Failure Analysis",
        "",
        f"- failed_count: {plan['failed_count']}",
        f"- error_type_counts: {plan['error_type_counts']}",
        "",
        "## Suggestions",
        "",
    ]
    for suggestion in plan["suggestions"]:
        lines.extend(
            [
                f"### {suggestion['benchmark_id']}",
                "",
                f"- candidate_id: `{suggestion['candidate_id']}`",
                f"- error_type: `{suggestion['error_type']}`",
                f"- severity: `{suggestion['severity']}`",
                f"- summary: {suggestion['summary']}",
                "",
                "Likely causes:",
            ]
        )
        lines.extend(f"- {item}" for item in suggestion["likely_causes"])
        lines.append("")
        lines.append("Actions:")
        lines.extend(f"- {item}" for item in suggestion["actions"])
        lines.append("")
        lines.append("Regression tests:")
        lines.extend(f"- {item}" for item in suggestion["regression_tests"])
        lines.append("")
        lines.append(f"Prompt hint: {suggestion['prompt_hint']}")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    payload = load_candidate_payload(args.input_json)
    manifest = load_manifest(args.manifest)
    tasks_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    plan = build_fix_plan(payload["candidate_results"], tasks_by_id)

    stem = args.input_json.stem
    output = args.output or ROOT / "outputs" / "fixes" / f"{stem}_fix_plan.json"
    report = args.report or ROOT / "outputs" / "fixes" / f"{stem}_fix_plan.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    report.write_text(render_fix_report(plan), encoding="utf-8")

    print(f"Wrote fix plan: {output}")
    print(f"Wrote fix report: {report}")
    print(f"failed_count={plan['failed_count']} error_types={plan['error_type_counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

