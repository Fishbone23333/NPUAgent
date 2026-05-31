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
from agents.llm_backend import make_llm_backend
from agents.planner import PlannerAgent
from agents.retriever import RetrieverAgent
from agents.rule_based_templates import supported_benchmark_ids
from benchmark.manifest import load_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate candidate metadata through a configurable LLM backend.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--backend", default="fixture", choices=["fixture", "openai-compatible"])
    parser.add_argument("--team", default="llm_agent")
    parser.add_argument("--case", action="append", default=None)
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--retrieval-limit", type=int, default=5)
    parser.add_argument("--write-submission", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument(
        "--metadata-output",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "llm_agent_candidates.json",
    )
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
    backend = make_llm_backend(args.backend)

    team_dir = args.output_dir / args.team
    if args.write_submission:
        team_dir.mkdir(parents=True, exist_ok=True)

    records = []
    written_files = []
    for benchmark_id in selected_ids:
        task = task_by_id.get(benchmark_id)
        if task is None:
            records.append({"benchmark_id": benchmark_id, "status": "missing_task"})
            continue
        plan = planner.plan(task)
        context = retriever.retrieve(task, plan, limit=args.retrieval_limit)
        candidates = coder.generate_with_llm(
            plan,
            task,
            context.results,
            backend,
            count=args.candidate_count,
        )

        written_candidate = None
        if args.write_submission:
            for candidate in candidates:
                if candidate.code:
                    path = write_submission_file(team_dir, task, candidate.code)
                    written_candidate = candidate.candidate_id
                    written_files.append(str(path.relative_to(ROOT)))
                    break

        records.append(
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

    if args.write_submission:
        meta = {
            "team_name": args.team,
            "description": "LLM backend generated submission. Real AI evidence only when backend_verified=true.",
            "backend": args.backend,
            "generated_cases": selected_ids,
        }
        (team_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    payload = {
        "team": args.team,
        "backend": args.backend,
        "backend_verified": bool(getattr(backend, "backend_verified", False)),
        "model": getattr(backend, "model", None),
        "selected_cases": selected_ids,
        "written_files": written_files,
        "records": records,
        "evidence_boundary": (
            "fixture backend is only for local plumbing tests. Development audit accepts real LLM evidence only when "
            "candidate llm_metadata.backend_verified is true and provider is not fixture."
        ),
    }
    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"backend={args.backend} backend_verified={payload['backend_verified']}")
    print(f"Wrote LLM candidate metadata: {args.metadata_output}")
    print(f"records={len(records)} written_files={len(written_files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
