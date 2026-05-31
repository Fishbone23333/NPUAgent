from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from validator.metrics import summarize_candidate_results
from validator.scoring import compute_score_breakdown


CORRECTNESS_DETAIL_KEYS = [
    "max_abs_diff",
    "max_rel_diff",
    "atol",
    "rtol",
    "output_type",
    "output_types",
    "expected_output_type",
    "actual_output_type",
    "output_count",
    "expected_output_count",
    "actual_output_count",
    "output_count_match",
    "output_shape",
    "output_shapes",
    "expected_shape",
    "actual_shape",
    "expected_shapes",
    "actual_shapes",
    "shape_match",
    "output_dtype",
    "output_dtypes",
    "expected_dtype",
    "actual_dtype",
    "expected_dtypes",
    "actual_dtypes",
    "dtype_match",
    "allclose",
    "passed",
    "correct",
    "success",
]


def load_runner_report(path: str | Path) -> dict[str, Any]:
    report_path = Path(path)
    with report_path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def correctness_flag(case: dict[str, Any]) -> bool:
    value = case.get("correctness")
    if isinstance(value, bool):
        return value
    if isinstance(value, dict):
        for key in ["passed", "correct", "success", "is_correct", "allclose"]:
            if key in value:
                return bool(value[key])
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"true", "pass", "passed", "correct", "success"}
    if value is None:
        return case.get("status") == "pass"
    return bool(value)


def extract_correctness_details(report: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    details: dict[str, Any] = {}

    correctness_value = case.get("correctness")
    if isinstance(correctness_value, dict):
        for key in CORRECTNESS_DETAIL_KEYS:
            if key in correctness_value:
                details[key] = correctness_value[key]

    for nested_key in ["correctness_details", "comparison", "outputs"]:
        nested_value = case.get(nested_key)
        if isinstance(nested_value, dict):
            for key in CORRECTNESS_DETAIL_KEYS:
                if key in nested_value:
                    details[key] = nested_value[key]

    for key in CORRECTNESS_DETAIL_KEYS:
        if key in case:
            details[key] = case[key]

    bench_config = report.get("bench_config", {})
    for key in ["atol", "rtol"]:
        if key not in details and key in bench_config:
            details[key] = bench_config[key]

    return details


def case_to_candidate_result(report: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    case_name = case.get("case", "")
    benchmark_id = case_name.replace("/", "_")
    status = case.get("status")
    correct = correctness_flag(case) and status == "pass"
    tier = case.get("tier") or case_name.split("/")[0]
    score = compute_score_breakdown(tier, case.get("speedup"), correct=correct)
    correctness_details = extract_correctness_details(report, case)
    return {
        "benchmark_id": benchmark_id,
        "candidate_id": f"{report.get('team_name', 'unknown')}_{benchmark_id}",
        "team_name": report.get("team_name"),
        "tier": tier,
        "tier_weight": score["tier_weight"],
        "compile_success": status != "error",
        "runtime_success": status in {"pass", "fail"},
        "correct_i": correct,
        "max_abs_error": case.get("max_abs_diff"),
        "max_rel_error": case.get("max_rel_diff"),
        "correctness_details": correctness_details,
        "latency_ms": case.get("solution_ms"),
        "baseline_latency_ms": case.get("baseline_ms"),
        "speedup_i": case.get("speedup"),
        "score": score["official_raw_score"],
        "official_raw_score": score["official_raw_score"],
        "weighted_score": score["official_weighted_score"],
        "official_weighted_score": score["official_weighted_score"],
        "runner_score": case.get("score"),
        "runner_weighted_score": case.get("weighted_score"),
        "error_type": None if correct else infer_error_type(case),
        "error": case.get("error"),
        "source_case": case_name,
    }


def infer_error_type(case: dict[str, Any]) -> str | None:
    status = case.get("status")
    if status == "pass":
        return None
    if status == "fail":
        return "wrong_result"
    if status == "error":
        return "runner_error"
    return status or "unknown_failure"


def import_runner_report(path: str | Path) -> dict[str, Any]:
    report = load_runner_report(path)
    candidates = [case_to_candidate_result(report, case) for case in report.get("cases", [])]
    return {
        "team_name": report.get("team_name"),
        "device": report.get("device"),
        "timestamp": report.get("timestamp"),
        "bench_config": report.get("bench_config", {}),
        "candidate_results": candidates,
        "summary": summarize_candidate_results(candidates),
        "runner_summary": report.get("summary", {}),
    }


def render_import_summary(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    runner_summary = payload.get("runner_summary", {})
    lines = [
        f"# Runner Import Summary: {payload.get('team_name')}",
        "",
        f"- device: {payload.get('device')}",
        f"- candidates: {int(summary['candidate_count'])}",
        f"- Pass@1: {summary['pass_at_1']:.2f}",
        f"- Pass@4: {summary['pass_at_4']:.2f}",
        f"- fast_1.0: {summary['fast_1_0']:.2f}",
        f"- fast_1.1: {summary['fast_1_1']:.2f}",
        f"- fast_1.2: {summary['fast_1_2']:.2f}",
        f"- runner passed: {runner_summary.get('passed', 0)}",
        f"- runner failed: {runner_summary.get('failed', 0)}",
        f"- runner weighted score: {runner_summary.get('total_weighted_score', 0)}",
        "",
        "## Cases",
        "",
        "| case | status | correct | speedup | max_abs | max_rel | score | error |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in payload["candidate_results"]:
        lines.append(
            "| "
            f"`{item['source_case']}` | "
            f"{'pass' if item['correct_i'] else 'fail'} | "
            f"{item['correct_i']} | "
            f"{item.get('speedup_i')} | "
            f"{item.get('max_abs_error')} | "
            f"{item.get('max_rel_error')} | "
            f"{item.get('weighted_score')} | "
            f"{item.get('error') or ''} |"
        )
    return "\n".join(lines) + "\n"
