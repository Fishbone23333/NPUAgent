from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from agents.llm_codegen_tasks import (  # noqa: E402
    build_llm_codegen_task_package,
    write_llm_codegen_task_package,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build an auditable JSONL task package for offline or API-backed LLM code generation."
    )
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--case", action="append", default=None)
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--retrieval-limit", type=int, default=5)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "llm_codegen_tasks")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_llm_codegen_task_package(
        root=ROOT,
        manifest_path=args.manifest,
        cases=args.case,
        candidate_count=args.candidate_count,
        retrieval_limit=args.retrieval_limit,
    )
    outputs = write_llm_codegen_task_package(payload, args.output_dir)
    print(f"status={payload['status']}")
    print(f"request_count={payload['request_count']}")
    print(f"selected_cases={len(payload['selected_cases'])}")
    print(f"requests={outputs['requests']}")
    print(f"manifest={outputs['manifest']}")
    print(f"report={outputs['report']}")
    return 0 if payload["status"] in {"complete", "partial"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
