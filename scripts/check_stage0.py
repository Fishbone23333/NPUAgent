from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from agents.coder import CoderAgent
from agents.planner import PlannerAgent
from benchmark.manifest import load_manifest, summarize_manifest
from reporter.summary import render_markdown_summary
from validator.metrics import speedup, summarize_candidate_results


def main() -> int:
    manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
    manifest_summary = summarize_manifest(manifest)

    first_task = manifest["tasks"][0]
    plan = PlannerAgent().plan(first_task)
    drafts = CoderAgent().draft_candidates(plan, count=4)

    sample_results = []
    for index, draft in enumerate(drafts):
        latency = 0.8 + index * 0.2
        baseline = 1.0
        sample_results.append(
            {
                "benchmark_id": first_task["benchmark_id"],
                "candidate_id": draft.candidate_id,
                "compile_success": True,
                "runtime_success": True,
                "correct_i": index in (0, 2),
                "latency_ms": latency,
                "baseline_latency_ms": baseline,
                "speedup_i": speedup(baseline, latency),
                "error_type": None if index in (0, 2) else "wrong_result",
            }
        )

    metric_summary = summarize_candidate_results(sample_results)
    report = render_markdown_summary(first_task["benchmark_id"], sample_results)

    print("Stage 0 check passed.")
    print(f"Manifest tasks: {manifest_summary['task_count']}")
    print(f"Task types: {manifest_summary['counts_by_type']}")
    print(f"Draft candidates: {len(drafts)}")
    print(f"Pass@4 sample: {metric_summary['pass_at_4']:.2f}")
    print(f"fast_1.0 sample: {metric_summary['fast_1_0']:.2f}")
    print("")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

