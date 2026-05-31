from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from agents.fixer import FixerAgent
from benchmark.runner_results import import_runner_report


def load_failure_source(path: str | Path) -> dict[str, Any]:
    source_path = Path(path)
    with source_path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    if "cases" in payload:
        return import_runner_report(source_path)
    return payload


def candidate_results_from_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(payload.get("candidate_results"), list):
        return list(payload["candidate_results"])

    if isinstance(payload.get("tasks"), list):
        candidates: list[dict[str, Any]] = []
        for task in payload["tasks"]:
            for item in task.get("candidates", []):
                enriched = dict(item)
                enriched.setdefault("benchmark_id", task.get("benchmark_id"))
                enriched.setdefault("task_pass_at_4", task.get("pass_at_4"))
                candidates.append(enriched)
        return candidates

    if isinstance(payload.get("task_results"), list):
        candidates = []
        for task in payload["task_results"]:
            candidates.extend(task.get("results", []))
        return candidates

    return []


def safe_case_id(*parts: object) -> str:
    text = "__".join(str(part) for part in parts if part not in (None, ""))
    text = re.sub(r"[^A-Za-z0-9_.-]+", "_", text)
    return text.strip("_") or "unknown_failure"


def extract_failure_cases(
    payload: dict[str, Any],
    *,
    tasks_by_id: dict[str, dict[str, Any]] | None = None,
    source_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    tasks_by_id = tasks_by_id or {}
    fixer = FixerAgent()
    failures: list[dict[str, Any]] = []
    source = str(source_path) if source_path is not None else None
    source_npu_verified = bool(payload.get("npu_verified"))
    source_devices = payload.get("devices") or ([payload.get("device")] if payload.get("device") else [])

    for result in candidate_results_from_payload(payload):
        if result.get("correct_i") is True:
            continue
        benchmark_id = result.get("benchmark_id", "unknown")
        task = tasks_by_id.get(benchmark_id, {})
        suggestion = fixer.suggest(result, task).to_dict()
        case_id = safe_case_id(
            benchmark_id,
            result.get("candidate_team") or result.get("team_name"),
            result.get("candidate_id"),
            suggestion["error_type"],
        )
        failures.append(
            {
                "case_id": case_id,
                "benchmark_id": benchmark_id,
                "op_name": task.get("op_name") or benchmark_id,
                "op_type": task.get("op_type") or result.get("op_type"),
                "tier": task.get("tier") or result.get("tier"),
                "dtype": task.get("dtype") or result.get("dtype"),
                "candidate_id": result.get("candidate_id"),
                "candidate_team": result.get("candidate_team") or result.get("team_name"),
                "candidate_index": result.get("candidate_index"),
                "source_case": result.get("source_case"),
                "error_type": suggestion["error_type"],
                "severity": suggestion["severity"],
                "error": result.get("error"),
                "max_abs_error": result.get("max_abs_error"),
                "max_rel_error": result.get("max_rel_error"),
                "correctness_details": result.get("correctness_details") or {},
                "latency_ms": result.get("latency_ms"),
                "baseline_latency_ms": result.get("baseline_latency_ms"),
                "speedup_i": result.get("speedup_i"),
                "compile_success": result.get("compile_success"),
                "runtime_success": result.get("runtime_success"),
                "source_path": source,
                "source_devices": source_devices,
                "npu_verified": source_npu_verified,
                "fix_suggestion": suggestion,
            }
        )
    return failures


def build_failure_library(cases: list[dict[str, Any]]) -> dict[str, Any]:
    error_type_counts: dict[str, int] = {}
    op_type_counts: dict[str, int] = {}
    npu_verified_count = 0
    for case in cases:
        error_type = str(case.get("error_type") or "unknown_failure")
        op_type = str(case.get("op_type") or "unknown")
        error_type_counts[error_type] = error_type_counts.get(error_type, 0) + 1
        op_type_counts[op_type] = op_type_counts.get(op_type, 0) + 1
        if case.get("npu_verified"):
            npu_verified_count += 1
    return {
        "case_count": len(cases),
        "npu_verified_count": npu_verified_count,
        "error_type_counts": dict(sorted(error_type_counts.items())),
        "op_type_counts": dict(sorted(op_type_counts.items())),
        "cases": cases,
    }


def render_failure_case_markdown(case: dict[str, Any]) -> str:
    suggestion = case.get("fix_suggestion", {})
    lines = [
        f"# Failure Case: {case['case_id']}",
        "",
        "## Metadata",
        "",
        f"- benchmark_id: `{case.get('benchmark_id')}`",
        f"- candidate_id: `{case.get('candidate_id')}`",
        f"- candidate_team: `{case.get('candidate_team')}`",
        f"- candidate_index: `{case.get('candidate_index')}`",
        f"- op_type: `{case.get('op_type')}`",
        f"- tier: `{case.get('tier')}`",
        f"- dtype: `{case.get('dtype')}`",
        f"- npu_verified: `{case.get('npu_verified')}`",
        f"- source_devices: `{case.get('source_devices')}`",
        "",
        "## Failure",
        "",
        f"- error_type: `{case.get('error_type')}`",
        f"- severity: `{case.get('severity')}`",
        f"- error: {case.get('error') or ''}",
        f"- max_abs_error: `{case.get('max_abs_error')}`",
        f"- max_rel_error: `{case.get('max_rel_error')}`",
        "",
        "## Correctness Details",
        "",
        f"```json\n{json.dumps(case.get('correctness_details') or {}, ensure_ascii=False, indent=2)}\n```",
        "",
        "## Likely Causes",
        "",
    ]
    lines.extend(f"- {item}" for item in suggestion.get("likely_causes", []))
    lines.extend(["", "## Actions", ""])
    lines.extend(f"- {item}" for item in suggestion.get("actions", []))
    lines.extend(["", "## Regression Tests", ""])
    lines.extend(f"- {item}" for item in suggestion.get("regression_tests", []))
    lines.extend(["", "## Prompt Hint", "", suggestion.get("prompt_hint", "")])
    lines.append("")
    return "\n".join(lines)


def render_failure_library_report(library: dict[str, Any]) -> str:
    lines = [
        "# Failure Case Library",
        "",
        f"- case_count: {library['case_count']}",
        f"- npu_verified_count: {library['npu_verified_count']}",
        f"- error_type_counts: `{library['error_type_counts']}`",
        f"- op_type_counts: `{library['op_type_counts']}`",
        "",
        "| case_id | benchmark_id | candidate | error_type | npu_verified |",
        "| --- | --- | --- | --- | --- |",
    ]
    for case in library["cases"]:
        lines.append(
            "| "
            f"`{case['case_id']}` | "
            f"`{case.get('benchmark_id')}` | "
            f"`{case.get('candidate_id')}` | "
            f"`{case.get('error_type')}` | "
            f"`{case.get('npu_verified')}` |"
        )
    return "\n".join(lines) + "\n"
