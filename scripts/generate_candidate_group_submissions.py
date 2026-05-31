from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from agents.coder import CandidateDraft, CoderAgent
from agents.planner import PlannerAgent
from agents.retriever import RetrieverAgent
from agents.rule_based_templates import supported_benchmark_ids
from benchmark.manifest import load_manifest
from scripts.package_submission import package_submission


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate 4 official-runner teams for candidate-level Pass@4.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--team-prefix", default="rag_agent")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--metadata-output", type=Path, default=ROOT / "outputs" / "candidates" / "rag_agent_candidate_group.json")
    parser.add_argument("--case", action="append", default=None)
    parser.add_argument("--retrieval-limit", type=int, default=5)
    parser.add_argument("--package", action="store_true")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument(
        "--validate-script",
        type=Path,
        default=ROOT
        / ".external"
        / "akg"
        / "akg_agents"
        / "benchmark"
        / "akg_kernels_bench_lite"
        / "tools"
        / "validate_submission.py",
    )
    parser.add_argument(
        "--bench-dir",
        type=Path,
        default=ROOT / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite",
    )
    return parser.parse_args()


def team_name(prefix: str, candidate_index: int) -> str:
    return f"{prefix}_cand{candidate_index + 1}"


def write_submission_file(team_dir: Path, task: dict[str, Any], code: str) -> Path:
    target_path = team_dir / task["tier"] / f"{task['op_name']}.py"
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(code, encoding="utf-8")
    return target_path


def validate_package(package_path: Path, validate_script: Path, bench_dir: Path) -> dict[str, Any]:
    if not validate_script.exists():
        return {"status": "skipped_missing_validator", "validate_script": str(validate_script)}
    command = [sys.executable, str(validate_script), str(package_path), "--bench-dir", str(bench_dir)]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return {
        "status": "pass" if completed.returncode == 0 else "fail",
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "command": command,
    }


def select_candidate(candidates: list[CandidateDraft], candidate_index: int) -> CandidateDraft | None:
    if candidate_index >= len(candidates):
        return None
    candidate = candidates[candidate_index]
    if candidate.code is None:
        return None
    return candidate


def generate_candidate_group(
    *,
    manifest: dict[str, Any],
    selected_ids: list[str],
    team_prefix: str,
    candidate_count: int,
    output_dir: Path,
    retrieval_limit: int,
) -> dict[str, Any]:
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    planner = PlannerAgent()
    retriever = RetrieverAgent(ROOT)
    coder = CoderAgent()

    team_records = [
        {
            "team": team_name(team_prefix, index),
            "candidate_index": index + 1,
            "written_files": [],
            "records": [],
        }
        for index in range(candidate_count)
    ]

    for benchmark_id in selected_ids:
        task = task_by_id.get(benchmark_id)
        if task is None:
            for record in team_records:
                record["records"].append({"benchmark_id": benchmark_id, "status": "missing_task"})
            continue

        plan = planner.plan(task)
        context = retriever.retrieve(task, plan, limit=retrieval_limit)
        candidates = coder.generate_with_context(plan, context.results, count=candidate_count)

        for index, team_record in enumerate(team_records):
            candidate = select_candidate(candidates, index)
            status = "missing_code"
            written_file = None
            if candidate is not None:
                current_team_dir = output_dir / str(team_record["team"])
                path = write_submission_file(current_team_dir, task, candidate.code or "")
                try:
                    written_file = str(path.relative_to(ROOT))
                except ValueError:
                    written_file = str(path)
                team_record["written_files"].append(written_file)
                status = "written"

            team_record["records"].append(
                {
                    "benchmark_id": benchmark_id,
                    "task": {
                        "op_name": task["op_name"],
                        "op_type": task["op_type"],
                        "tier": task["tier"],
                        "dtype": task["dtype"],
                    },
                    "plan": asdict(plan),
                    "retrieval": asdict(context),
                    "candidate": asdict(candidates[index]) if index < len(candidates) else None,
                    "status": status,
                    "written_file": written_file,
                }
            )

    for team_record in team_records:
        team_dir = output_dir / str(team_record["team"])
        team_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "team_name": team_record["team"],
            "group_name": team_prefix,
            "candidate_index": team_record["candidate_index"],
            "candidate_count": candidate_count,
            "description": "Candidate-group submission for Pass@4 evaluation.",
            "generated_cases": selected_ids,
        }
        (team_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "team_prefix": team_prefix,
        "candidate_count": candidate_count,
        "selected_cases": selected_ids,
        "teams": team_records,
    }


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    selected_ids = args.case or supported_benchmark_ids()
    payload = generate_candidate_group(
        manifest=manifest,
        selected_ids=selected_ids,
        team_prefix=args.team_prefix,
        candidate_count=args.candidate_count,
        output_dir=args.output_dir,
        retrieval_limit=args.retrieval_limit,
    )

    package_records = []
    if args.package or args.validate:
        for item in payload["teams"]:
            current_team = item["team"]
            package_path = args.output_dir / f"{current_team}.tar.gz"
            package_submission(args.output_dir / current_team, package_path)
            package_record = {
                "team": current_team,
                "package": str(package_path.relative_to(ROOT)),
            }
            if args.validate:
                package_record["validation"] = validate_package(package_path, args.validate_script, args.bench_dir)
            package_records.append(package_record)
    payload["packages"] = package_records

    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote candidate group metadata: {args.metadata_output}")
    print(f"teams={len(payload['teams'])} cases={len(selected_ids)} packages={len(package_records)}")
    failed_validations = [
        item for item in package_records if item.get("validation", {}).get("status") not in {None, "pass", "skipped_missing_validator"}
    ]
    return 1 if failed_validations else 0


if __name__ == "__main__":
    raise SystemExit(main())
