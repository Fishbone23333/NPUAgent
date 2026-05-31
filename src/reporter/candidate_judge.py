from __future__ import annotations

import json
from pathlib import Path
from statistics import mean
from typing import Any


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def numeric(value: Any, default: float = 0.0) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return default


def candidate_rank_key(candidate: dict[str, Any]) -> tuple[float, float, float, float, float]:
    correct = 1.0 if candidate.get("correct_i") else 0.0
    runtime_success = 1.0 if candidate.get("runtime_success") else 0.0
    compile_success = 1.0 if candidate.get("compile_success") else 0.0
    speedup = numeric(candidate.get("speedup_i"), -1.0)
    score = numeric(candidate.get("official_weighted_score", candidate.get("weighted_score", candidate.get("score"))), 0.0)
    latency = numeric(candidate.get("latency_ms"), 1e18)
    return (correct, runtime_success, compile_success, speedup, score, -latency)


def classify_candidate(candidate: dict[str, Any]) -> str:
    if not candidate.get("compile_success"):
        return "compile_failed"
    if not candidate.get("runtime_success"):
        return "runtime_failed"
    if not candidate.get("correct_i"):
        return str(candidate.get("error_type") or "incorrect")
    speedup = numeric(candidate.get("speedup_i"), 0.0)
    if speedup > 1.1:
        return "correct_fast_1_1"
    if speedup > 1.0:
        return "correct_fast_1_0"
    return "correct_baseline_or_slower"


def explain_candidate(candidate: dict[str, Any]) -> str:
    classification = classify_candidate(candidate)
    if classification.startswith("correct_fast"):
        return f"正确且 speedup_i={numeric(candidate.get('speedup_i')):.4f}，优先作为当前最佳候选。"
    if classification == "correct_baseline_or_slower":
        return "正确性通过，但当前未明显快于基线；适合保底或后续性能优化。"
    if classification == "compile_failed":
        return "编译失败，需优先修复 API、shape、dtype 或依赖问题。"
    if classification == "runtime_failed":
        return "运行失败，需检查输入输出协议、设备迁移或运行时异常。"
    return f"结果不正确或误差超限，错误类型：{candidate.get('error_type') or 'unknown'}。"


def judge_task(task: dict[str, Any]) -> dict[str, Any]:
    candidates = list(task.get("candidates", []))
    ranked = sorted(candidates, key=candidate_rank_key, reverse=True)
    judged_candidates = []
    for rank, candidate in enumerate(ranked, start=1):
        judged_candidates.append(
            {
                "rank": rank,
                "candidate_id": candidate.get("candidate_id"),
                "candidate_team": candidate.get("candidate_team") or candidate.get("team_name"),
                "candidate_index": candidate.get("candidate_index"),
                "tier": candidate.get("tier"),
                "tier_weight": candidate.get("tier_weight"),
                "correct_i": bool(candidate.get("correct_i")),
                "compile_success": bool(candidate.get("compile_success")),
                "runtime_success": bool(candidate.get("runtime_success")),
                "latency_ms": candidate.get("latency_ms"),
                "baseline_latency_ms": candidate.get("baseline_latency_ms"),
                "speedup_i": candidate.get("speedup_i"),
                "official_raw_score": candidate.get("official_raw_score", candidate.get("score")),
                "weighted_score": candidate.get("weighted_score", candidate.get("score")),
                "official_weighted_score": candidate.get("official_weighted_score", candidate.get("weighted_score")),
                "classification": classify_candidate(candidate),
                "judge_reason": explain_candidate(candidate),
                "error_type": candidate.get("error_type"),
                "error": candidate.get("error"),
            }
        )

    best = judged_candidates[0] if judged_candidates else None
    correct_candidates = [item for item in judged_candidates if item["correct_i"]]
    fast_candidates = [item for item in correct_candidates if numeric(item.get("speedup_i"), 0.0) > 1.0]
    return {
        "benchmark_id": task.get("benchmark_id"),
        "candidate_count": len(candidates),
        "pass_at_1": task.get("pass_at_1"),
        "pass_at_4": task.get("pass_at_4"),
        "fast_1_0": task.get("fast_1_0"),
        "fast_1_1": task.get("fast_1_1"),
        "best_speedup_i": task.get("best_speedup_i"),
        "task_best_weighted_score": task.get("task_best_weighted_score"),
        "max_possible_weighted_score": task.get("max_possible_weighted_score"),
        "score_rate": task.get("score_rate"),
        "selected_candidate": best,
        "correct_candidate_count": len(correct_candidates),
        "fast_candidate_count": len(fast_candidates),
        "ranked_candidates": judged_candidates,
        "next_action": task_next_action(best, correct_candidates, fast_candidates),
    }


def task_next_action(
    best: dict[str, Any] | None,
    correct_candidates: list[dict[str, Any]],
    fast_candidates: list[dict[str, Any]],
) -> str:
    if best is None:
        return "missing_candidates"
    if not correct_candidates:
        return "repair_correctness_first"
    if not fast_candidates:
        return "optimize_performance_after_correctness"
    return "keep_best_and_profile_variants"


def build_candidate_judge_report(
    *,
    candidate_group_summary: dict[str, Any] | None,
    npu_cloud_verification: dict[str, Any] | None = None,
) -> dict[str, Any]:
    summary = candidate_group_summary or {}
    cloud = npu_cloud_verification or {}
    tasks = [judge_task(task) for task in summary.get("tasks", [])]
    selected = [task.get("selected_candidate") for task in tasks if task.get("selected_candidate")]
    selected_correct = [item for item in selected if item.get("correct_i")]
    selected_fast = [item for item in selected_correct if numeric(item.get("speedup_i"), 0.0) > 1.0]
    best_speedups = [numeric(item.get("speedup_i"), 0.0) for item in selected_correct if item.get("speedup_i") is not None]
    selected_weighted_scores = [
        numeric(item.get("official_weighted_score", item.get("weighted_score")), 0.0)
        for item in selected_correct
    ]
    npu_verified = bool(summary.get("npu_verified"))
    competition_metric_allowed = bool(cloud.get("accepted_for_competition_metrics")) and npu_verified

    return {
        "status": "complete" if tasks else "missing",
        "team_prefix": summary.get("team_prefix"),
        "device_list": summary.get("devices", []),
        "npu_verified": npu_verified,
        "competition_metric_allowed": competition_metric_allowed,
        "evidence_level": "real_npu_runner" if competition_metric_allowed else (
            "npu_unaccepted_or_local_fixture" if npu_verified else "local_fixture_or_dry_run"
        ),
        "task_count": len(tasks),
        "candidate_count": summary.get("candidate_count", 0),
        "selected_correct_count": len(selected_correct),
        "selected_fast_count": len(selected_fast),
        "selected_correct_rate": len(selected_correct) / len(tasks) if tasks else 0.0,
        "selected_fast_rate": len(selected_fast) / len(tasks) if tasks else 0.0,
        "mean_selected_speedup_i": mean(best_speedups) if best_speedups else 0.0,
        "total_selected_weighted_score": sum(selected_weighted_scores),
        "mean_selected_weighted_score": mean(selected_weighted_scores) if selected_weighted_scores else 0.0,
        "official_score_summary": summary.get("official_score_summary", {}),
        "tasks": tasks,
        "claim_boundary": (
            "Candidate Judge ranks candidates from available summary metrics. If competition_metric_allowed=false, "
            "rankings are engineering guidance only and must not be reported as official NPU results."
        ),
    }


def render_candidate_judge_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Candidate Judge And Profiler Report",
        "",
        "## Summary",
        "",
        f"- status: `{payload.get('status')}`",
        f"- team_prefix: `{payload.get('team_prefix')}`",
        f"- devices: `{payload.get('device_list')}`",
        f"- npu_verified: `{payload.get('npu_verified')}`",
        f"- competition_metric_allowed: `{payload.get('competition_metric_allowed')}`",
        f"- evidence_level: `{payload.get('evidence_level')}`",
        f"- task_count: {payload.get('task_count')}",
        f"- candidate_count: {payload.get('candidate_count')}",
        f"- selected_correct_count: {payload.get('selected_correct_count')}",
        f"- selected_fast_count: {payload.get('selected_fast_count')}",
        f"- selected_correct_rate: {float(payload.get('selected_correct_rate') or 0.0):.2f}",
        f"- selected_fast_rate: {float(payload.get('selected_fast_rate') or 0.0):.2f}",
        f"- mean_selected_speedup_i: {float(payload.get('mean_selected_speedup_i') or 0.0):.4f}",
        f"- total_selected_weighted_score: {float(payload.get('total_selected_weighted_score') or 0.0):.2f}",
        f"- mean_selected_weighted_score: {float(payload.get('mean_selected_weighted_score') or 0.0):.2f}",
        "",
        "> The judge explains candidate selection. Official claims require accepted real NPU runner evidence.",
        "",
        "## Selected Candidates",
        "",
        "| case | selected | team | class | speedup | weighted_score | next_action | reason |",
        "| --- | --- | --- | --- | ---: | ---: | --- | --- |",
    ]
    for task in payload.get("tasks", []):
        selected = task.get("selected_candidate") or {}
        reason = str(selected.get("judge_reason", "")).replace("|", "\\|")
        lines.append(
            "| "
            f"`{task.get('benchmark_id')}` | "
            f"`{selected.get('candidate_id')}` | "
            f"`{selected.get('candidate_team')}` | "
            f"`{selected.get('classification')}` | "
            f"{numeric(selected.get('speedup_i'), 0.0):.4f} | "
            f"{numeric(selected.get('official_weighted_score', selected.get('weighted_score')), 0.0):.2f} | "
            f"`{task.get('next_action')}` | "
            f"{reason} |"
        )

    lines.extend(["", "## Per-Task Ranking", ""])
    for task in payload.get("tasks", []):
        lines.extend(
            [
                f"### `{task.get('benchmark_id')}`",
                "",
                "| rank | candidate | team | correct | speedup | weighted_score | class |",
                "| ---: | --- | --- | --- | ---: | ---: | --- |",
            ]
        )
        for candidate in task.get("ranked_candidates", []):
            lines.append(
                "| "
                f"{candidate.get('rank')} | "
                f"`{candidate.get('candidate_id')}` | "
                f"`{candidate.get('candidate_team')}` | "
                f"`{candidate.get('correct_i')}` | "
                f"{numeric(candidate.get('speedup_i'), 0.0):.4f} | "
                f"{numeric(candidate.get('official_weighted_score', candidate.get('weighted_score')), 0.0):.2f} | "
                f"`{candidate.get('classification')}` |"
            )
        lines.append("")

    lines.extend(["", f"> {payload.get('claim_boundary')}", ""])
    return "\n".join(lines)
