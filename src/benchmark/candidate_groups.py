from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from benchmark.runner_results import import_runner_report
from validator.metrics import fast_p, pass_at_n, summarize_candidate_results
from validator.scoring import enrich_candidate_score, get_tier_weight, numeric


def candidate_team_name(prefix: str, candidate_index: int) -> str:
    return f"{prefix}_cand{candidate_index}"


def load_candidate_group_reports(
    runner_dir: str | Path,
    *,
    team_prefix: str,
    candidate_count: int = 4,
) -> list[dict[str, Any]]:
    runner_path = Path(runner_dir)
    reports: list[dict[str, Any]] = []
    for index in range(1, candidate_count + 1):
        team = candidate_team_name(team_prefix, index)
        report_path = runner_path / f"{team}.json"
        if not report_path.exists():
            reports.append(
                {
                    "team_name": team,
                    "candidate_team_name": team,
                    "candidate_index": index,
                    "missing": True,
                    "candidate_results": [],
                    "summary": summarize_candidate_results([]),
                }
            )
            continue
        payload = import_runner_report(report_path)
        payload["candidate_team_name"] = team
        payload["candidate_index"] = index
        payload["missing"] = False
        reports.append(payload)
    return reports


def summarize_candidate_group(reports: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    all_candidates: list[dict[str, Any]] = []
    missing_teams = [report.get("candidate_team_name") or report["team_name"] for report in reports if report.get("missing")]
    devices = sorted({str(report.get("device")) for report in reports if report.get("device")})

    for report in reports:
        candidate_index = report.get("candidate_index")
        for item in report.get("candidate_results", []):
            enriched = enrich_candidate_score(item)
            enriched["candidate_index"] = candidate_index
            enriched["candidate_team"] = report.get("candidate_team_name") or report.get("team_name")
            grouped[enriched["benchmark_id"]].append(enriched)
            all_candidates.append(enriched)

    task_rows: list[dict[str, Any]] = []
    for benchmark_id, candidates in sorted(grouped.items()):
        candidates.sort(key=lambda item: item.get("candidate_index") or 999)
        correct_flags = [bool(item.get("correct_i")) for item in candidates]
        tier = str(next((item.get("tier") for item in candidates if item.get("tier")), "t1"))
        tier_weight = get_tier_weight(tier)
        correct_candidates = [item for item in candidates if item.get("correct_i")]
        best_candidate = max(
            correct_candidates,
            key=lambda item: numeric(item.get("official_weighted_score", item.get("weighted_score"))) or 0.0,
            default=None,
        )
        task_best_weighted_score = (
            numeric((best_candidate or {}).get("official_weighted_score", (best_candidate or {}).get("weighted_score")))
            or 0.0
        )
        task_rows.append(
            {
                "benchmark_id": benchmark_id,
                "tier": tier,
                "tier_weight": tier_weight,
                "candidate_count": len(candidates),
                "pass_at_1": pass_at_n(correct_flags, 1),
                "pass_at_4": pass_at_n(correct_flags, 4),
                "fast_1_0": fast_p(candidates, 1.0),
                "fast_1_1": fast_p(candidates, 1.1),
                "fast_1_2": fast_p(candidates, 1.2),
                "best_speedup_i": max(
                    (item.get("speedup_i") or 0.0 for item in candidates if item.get("correct_i")),
                    default=0.0,
                ),
                "task_best_candidate_id": (best_candidate or {}).get("candidate_id"),
                "task_best_candidate_team": (best_candidate or {}).get("candidate_team"),
                "task_best_raw_score": numeric((best_candidate or {}).get("official_raw_score", (best_candidate or {}).get("score"))) or 0.0,
                "task_best_weighted_score": task_best_weighted_score,
                "max_possible_weighted_score": 100.0 * tier_weight,
                "score_rate": task_best_weighted_score / (100.0 * tier_weight) if tier_weight else 0.0,
                "candidates": candidates,
            }
        )

    task_count = len(task_rows)
    official_score_summary = summarize_official_task_scores(task_rows)
    return {
        "team_prefix": infer_team_prefix(reports),
        "candidate_team_count": len(reports),
        "devices": devices,
        "npu_verified": bool(devices) and all(is_npu_device(device) for device in devices),
        "missing_teams": missing_teams,
        "task_count": task_count,
        "candidate_count": len(all_candidates),
        "overall_candidate_summary": summarize_candidate_results(all_candidates),
        "task_pass_at_1": sum(item["pass_at_1"] for item in task_rows) / task_count if task_count else 0.0,
        "task_pass_at_4": sum(item["pass_at_4"] for item in task_rows) / task_count if task_count else 0.0,
        "task_fast_1_0": sum(item["fast_1_0"] for item in task_rows) / task_count if task_count else 0.0,
        "task_fast_1_1": sum(item["fast_1_1"] for item in task_rows) / task_count if task_count else 0.0,
        "task_fast_1_2": sum(item["fast_1_2"] for item in task_rows) / task_count if task_count else 0.0,
        "official_score_summary": official_score_summary,
        "tasks": task_rows,
    }


def summarize_official_task_scores(task_rows: list[dict[str, Any]]) -> dict[str, Any]:
    total_weighted = round(sum(numeric(item.get("task_best_weighted_score")) or 0.0 for item in task_rows), 4)
    max_possible = round(sum(numeric(item.get("max_possible_weighted_score")) or 0.0 for item in task_rows), 4)
    by_tier: dict[str, dict[str, Any]] = {}
    for task in task_rows:
        tier = str(task.get("tier") or "unknown")
        tier_row = by_tier.setdefault(
            tier,
            {
                "task_count": 0,
                "candidate_count": 0,
                "pass_at_4_task_count": 0,
                "total_task_best_weighted_score": 0.0,
                "max_possible_weighted_score": 0.0,
                "best_speedups": [],
            },
        )
        tier_row["task_count"] += 1
        tier_row["candidate_count"] += int(task.get("candidate_count") or 0)
        tier_row["pass_at_4_task_count"] += 1 if task.get("pass_at_4") else 0
        tier_row["total_task_best_weighted_score"] = round(
            tier_row["total_task_best_weighted_score"] + (numeric(task.get("task_best_weighted_score")) or 0.0),
            4,
        )
        tier_row["max_possible_weighted_score"] = round(
            tier_row["max_possible_weighted_score"] + (numeric(task.get("max_possible_weighted_score")) or 0.0),
            4,
        )
        if task.get("best_speedup_i"):
            tier_row["best_speedups"].append(float(task["best_speedup_i"]))

    for tier_row in by_tier.values():
        max_score = tier_row["max_possible_weighted_score"]
        speedups = tier_row.pop("best_speedups")
        tier_row["score_rate"] = tier_row["total_task_best_weighted_score"] / max_score if max_score else 0.0
        tier_row["pass_at_4_rate"] = (
            tier_row["pass_at_4_task_count"] / tier_row["task_count"] if tier_row["task_count"] else 0.0
        )
        tier_row["mean_best_speedup_i"] = sum(speedups) / len(speedups) if speedups else 0.0

    return {
        "aggregation": "candidate_group_task_best",
        "total_task_best_weighted_score": total_weighted,
        "max_possible_weighted_score": max_possible,
        "score_rate": total_weighted / max_possible if max_possible else 0.0,
        "mean_task_best_weighted_score": total_weighted / len(task_rows) if task_rows else 0.0,
        "tiers": dict(sorted(by_tier.items())),
        "claim_boundary": (
            "This is a candidate-group best-of-N scoring estimate. It is official-formula aligned, "
            "but it becomes competition evidence only when sourced from accepted real Ascend NPU runner results."
        ),
    }


def infer_team_prefix(reports: list[dict[str, Any]]) -> str | None:
    for report in reports:
        team = str(report.get("candidate_team_name") or report.get("team_name") or "")
        if "_cand" in team:
            return team.rsplit("_cand", 1)[0]
    return None


def is_npu_device(device: str) -> bool:
    normalized = device.lower()
    return any(token in normalized for token in ("npu", "ascend", "910", "310"))


def render_candidate_group_summary(payload: dict[str, Any]) -> str:
    overall = payload["overall_candidate_summary"]
    official_scores = payload.get("official_score_summary", {})
    lines = [
        f"# Candidate Group Summary: {payload.get('team_prefix')}",
        "",
        f"- candidate_team_count: {payload['candidate_team_count']}",
        f"- devices: `{payload.get('devices', [])}`",
        f"- npu_verified: `{payload.get('npu_verified', False)}`",
        f"- task_count: {payload['task_count']}",
        f"- candidate_count: {payload['candidate_count']}",
        f"- missing_teams: `{payload['missing_teams']}`",
        f"- task Pass@1: {payload['task_pass_at_1']:.2f}",
        f"- task Pass@4: {payload['task_pass_at_4']:.2f}",
        f"- task fast_1.0: {payload['task_fast_1_0']:.2f}",
        f"- task fast_1.1: {payload['task_fast_1_1']:.2f}",
        f"- task fast_1.2: {payload['task_fast_1_2']:.2f}",
        f"- overall candidate Pass@4: {overall['pass_at_4']:.2f}",
        f"- task-best official weighted score: {float(official_scores.get('total_task_best_weighted_score') or 0.0):.2f} / {float(official_scores.get('max_possible_weighted_score') or 0.0):.2f}",
        f"- task-best official score rate: {float(official_scores.get('score_rate') or 0.0):.2f}",
        "",
        "> Score fields use the official speedup/tier formula but are only competition evidence when sourced from accepted real Ascend NPU runner results.",
        "",
        "## Tasks",
        "",
        "| benchmark_id | tier | candidates | Pass@1 | Pass@4 | fast_1.0 | best_speedup_i | best_weighted_score |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for task in payload["tasks"]:
        lines.append(
            "| "
            f"`{task['benchmark_id']}` | "
            f"`{task.get('tier')}` | "
            f"{task['candidate_count']} | "
            f"{task['pass_at_1']:.2f} | "
            f"{task['pass_at_4']:.2f} | "
            f"{task['fast_1_0']:.2f} | "
            f"{task['best_speedup_i']:.4f} | "
            f"{float(task.get('task_best_weighted_score') or 0.0):.2f} |"
        )
    lines.extend(["", "## Tier Score Summary", "", "| tier | tasks | Pass@4 tasks | score | max | score_rate | mean_best_speedup |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for tier, summary in (official_scores.get("tiers") or {}).items():
        lines.append(
            "| "
            f"`{tier}` | "
            f"{summary.get('task_count', 0)} | "
            f"{summary.get('pass_at_4_task_count', 0)} | "
            f"{float(summary.get('total_task_best_weighted_score') or 0.0):.2f} | "
            f"{float(summary.get('max_possible_weighted_score') or 0.0):.2f} | "
            f"{float(summary.get('score_rate') or 0.0):.2f} | "
            f"{float(summary.get('mean_best_speedup_i') or 0.0):.4f} |"
        )
    return "\n".join(lines) + "\n"
