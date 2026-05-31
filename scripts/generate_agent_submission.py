from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from agents.coder import CoderAgent
from agents.planner import PlannerAgent
from agents.retriever import RetrieverAgent
from agents.rule_based_templates import supported_benchmark_ids
from benchmark.manifest import load_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a Planner+Retriever+Coder submission.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--team", default="rag_agent")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--metadata-output", type=Path, default=ROOT / "outputs" / "candidates" / "rag_agent_candidates.json")
    parser.add_argument("--case", action="append", default=None)
    parser.add_argument("--retrieval-limit", type=int, default=5)
    return parser.parse_args()


def write_submission_file(team_dir: Path, task: dict, code: str) -> Path:
    target_path = team_dir / task["tier"] / f"{task['op_name']}.py"
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(code, encoding="utf-8")
    return target_path


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    selected_ids = args.case or supported_benchmark_ids()

    planner = PlannerAgent()
    retriever = RetrieverAgent(ROOT)
    coder = CoderAgent()

    team_dir = args.output_dir / args.team
    team_dir.mkdir(parents=True, exist_ok=True)

    generated_records = []
    written_files = []
    for benchmark_id in selected_ids:
        task = task_by_id.get(benchmark_id)
        if task is None:
            generated_records.append({"benchmark_id": benchmark_id, "status": "missing_task"})
            continue

        plan = planner.plan(task)
        context = retriever.retrieve(task, plan, limit=args.retrieval_limit)
        candidates = coder.generate_with_context(plan, context.results, count=4)

        written_candidate = None
        for candidate in candidates:
            if candidate.code:
                path = write_submission_file(team_dir, task, candidate.code)
                written_candidate = candidate.candidate_id
                written_files.append(str(path.relative_to(ROOT)))
                break

        generated_records.append(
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
                "candidates": [asdict(candidate) for candidate in candidates],
                "written_candidate": written_candidate,
            }
        )

    meta = {
        "team_name": args.team,
        "description": "Planner+Retriever+Coder generated submission with rule-based first candidates.",
        "generated_cases": selected_ids,
    }
    (team_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "team": args.team,
        "selected_cases": selected_ids,
        "written_files": written_files,
        "records": generated_records,
    }
    args.metadata_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote submission dir: {team_dir}")
    print(f"Wrote candidate metadata: {args.metadata_output}")
    print(f"generated_files={len(written_files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

