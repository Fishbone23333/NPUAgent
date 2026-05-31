from __future__ import annotations

from dataclasses import asdict
from typing import Any

from agents.coder import CoderAgent
from agents.planner import PlannerAgent
from validator.metrics import speedup, summarize_candidate_results
from validator.scoring import compute_score_breakdown


def estimate_dry_run_latency(task: dict[str, Any], candidate_index: int) -> tuple[float, float]:
    tier_factor = {"t1": 1.0, "t2": 1.5, "t3": 2.0}.get(task.get("tier"), 1.0)
    baseline_latency = 1.0 * tier_factor
    generated_latency = baseline_latency * (1.15 - candidate_index * 0.05)
    return baseline_latency, max(generated_latency, 0.1)


def dry_run_task(task: dict[str, Any], candidate_count: int = 4) -> dict[str, Any]:
    plan = PlannerAgent().plan(task)
    drafts = CoderAgent().draft_candidates(plan, count=candidate_count)

    results: list[dict[str, Any]] = []
    for index, draft in enumerate(drafts):
        baseline_latency, generated_latency = estimate_dry_run_latency(task, index)
        # Dry-run semantics: only candidates 2 and 4 are marked correct so Pass@4 can be tested
        # while Pass@1 remains sensitive to candidate ordering.
        correct = index in (1, 3)
        speedup_value = speedup(baseline_latency, generated_latency)
        score = compute_score_breakdown(task.get("tier", "t1"), speedup_value, correct=correct)
        results.append(
            {
                "benchmark_id": task["benchmark_id"],
                "candidate_id": draft.candidate_id,
                "tier": task.get("tier"),
                "tier_weight": score["tier_weight"],
                "strategy": draft.strategy,
                "compile_success": True,
                "runtime_success": True,
                "correct_i": correct,
                "max_abs_error": 0.0 if correct else None,
                "max_rel_error": 0.0 if correct else None,
                "latency_ms": generated_latency,
                "baseline_latency_ms": baseline_latency,
                "speedup_i": speedup_value,
                "score": score["official_raw_score"],
                "official_raw_score": score["official_raw_score"],
                "weighted_score": score["official_weighted_score"],
                "official_weighted_score": score["official_weighted_score"],
                "error_type": None if correct else "dry_run_wrong_result",
            }
        )

    return {
        "benchmark_id": task["benchmark_id"],
        "op_name": task["op_name"],
        "op_type": task["op_type"],
        "tier": task.get("tier"),
        "mode": "dry_run",
        "plan": asdict(plan),
        "candidates": [asdict(item) for item in drafts],
        "results": results,
        "summary": summarize_candidate_results(results),
    }


def dry_run_manifest(manifest: dict[str, Any], candidate_count: int = 4) -> dict[str, Any]:
    task_results = [dry_run_task(task, candidate_count=candidate_count) for task in manifest["tasks"]]
    all_candidates = [candidate for task in task_results for candidate in task["results"]]
    return {
        "mode": "dry_run",
        "manifest_status": manifest["status"],
        "task_count": len(task_results),
        "candidate_count": len(all_candidates),
        "task_results": task_results,
        "overall_summary": summarize_candidate_results(all_candidates),
    }
