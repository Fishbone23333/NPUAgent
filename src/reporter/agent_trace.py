from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def iter_generation_records(candidate_group_metadata: dict[str, Any] | None) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for team in (candidate_group_metadata or {}).get("teams", []):
        team_name = team.get("team")
        candidate_index = team.get("candidate_index")
        for record in team.get("records", []):
            records.append(
                {
                    **record,
                    "team": team_name,
                    "candidate_index": candidate_index,
                }
            )
    return records


def asset_type_counts(results: list[dict[str, Any]]) -> dict[str, int]:
    return dict(sorted(Counter(str(item.get("asset_type") or "unknown") for item in results).items()))


def top_assets(results: list[dict[str, Any]], *, limit: int = 6) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in results:
        grouped[str(item.get("asset_id") or "unknown")].append(item)
    assets: list[dict[str, Any]] = []
    for asset_id, refs in grouped.items():
        scores = [ref.get("score") for ref in refs if isinstance(ref.get("score"), (int, float))]
        assets.append(
            {
                "asset_id": asset_id,
                "asset_type": refs[0].get("asset_type") or "unknown",
                "path": refs[0].get("path") or "",
                "title": refs[0].get("title") or asset_id,
                "reference_count": len(refs),
                "max_score": max(scores) if scores else None,
            }
        )
    assets.sort(key=lambda item: (-int(item["reference_count"]), -(item["max_score"] or 0), str(item["asset_id"])))
    return assets[:limit]


def summarize_failures(failure_library: dict[str, Any] | None) -> dict[str, list[dict[str, Any]]]:
    by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in (failure_library or {}).get("cases", []):
        by_case[str(case.get("benchmark_id"))].append(case)
    return by_case


def summarize_repairs(repair_metadata: dict[str, Any] | None) -> dict[str, list[dict[str, Any]]]:
    by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for team in (repair_metadata or {}).get("teams", []):
        for repair in team.get("repairs", []):
            enriched = {**repair, "team": team.get("team"), "candidate_index": team.get("candidate_index")}
            by_case[str(repair.get("benchmark_id"))].append(enriched)
    return by_case


def build_agent_trace_report(
    *,
    candidate_group_metadata: dict[str, Any] | None,
    repair_metadata: dict[str, Any] | None = None,
    failure_library: dict[str, Any] | None = None,
    max_examples: int = 5,
) -> dict[str, Any]:
    records = iter_generation_records(candidate_group_metadata)
    failures_by_case = summarize_failures(failure_library)
    repairs_by_case = summarize_repairs(repair_metadata)
    case_records: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        case_records[str(record.get("benchmark_id"))].append(record)

    cases: list[dict[str, Any]] = []
    for benchmark_id, items in sorted(case_records.items()):
        retrieval_results: list[dict[str, Any]] = []
        strategies: list[str] = []
        teams: list[str] = []
        candidate_sources: list[str] = []
        planner_hints = []
        op_name = None
        op_type = None
        tier = None
        dtype = None
        for item in items:
            task = item.get("task") or {}
            plan = item.get("plan") or {}
            retrieval = item.get("retrieval") or {}
            candidate = item.get("candidate") or {}
            retrieval_results.extend(retrieval.get("results", []))
            if candidate.get("strategy"):
                strategies.append(str(candidate.get("strategy")))
            if item.get("team"):
                teams.append(str(item.get("team")))
            if candidate.get("source"):
                candidate_sources.append(str(candidate.get("source")))
            planner_hints.extend(plan.get("generation_hints", []))
            op_name = op_name or task.get("op_name") or plan.get("op_name")
            op_type = op_type or task.get("op_type") or plan.get("op_type")
            tier = tier or task.get("tier")
            dtype = dtype or task.get("dtype") or plan.get("dtype")

        case_failures = failures_by_case.get(benchmark_id, [])
        case_repairs = repairs_by_case.get(benchmark_id, [])
        sample = items[0] if items else {}
        sample_candidate = sample.get("candidate") or {}
        sample_retrieval = sample.get("retrieval") or {}
        cases.append(
            {
                "benchmark_id": benchmark_id,
                "op_name": op_name,
                "op_type": op_type,
                "tier": tier,
                "dtype": dtype,
                "candidate_count": len(items),
                "teams": sorted(set(teams)),
                "strategies": sorted(set(strategies)),
                "candidate_sources": dict(sorted(Counter(candidate_sources).items())),
                "planner_hint_count": len(planner_hints),
                "retrieved_asset_count": len(retrieval_results),
                "retrieved_asset_type_counts": asset_type_counts(retrieval_results),
                "top_assets": top_assets(retrieval_results),
                "failure_case_count": len(case_failures),
                "npu_verified_failure_case_count": sum(1 for case in case_failures if case.get("npu_verified")),
                "repair_record_count": len(case_repairs),
                "repair_sources": dict(sorted(Counter(repair.get("source", "unknown") for repair in case_repairs).items())),
                "sample_trace": {
                    "team": sample.get("team"),
                    "candidate_id": sample_candidate.get("candidate_id"),
                    "strategy": sample_candidate.get("strategy"),
                    "source": sample_candidate.get("source"),
                    "written_file": sample.get("written_file"),
                    "retrieval_query_prefix": str(sample_retrieval.get("query") or "")[:240],
                    "retrieval_result_count": len(sample_retrieval.get("results", [])),
                    "code_line_count": len(str(sample_candidate.get("code") or "").splitlines()),
                },
            }
        )

    strategy_counts = Counter()
    source_counts = Counter()
    retrieved_asset_count = 0
    for item in records:
        candidate = item.get("candidate") or {}
        if candidate.get("strategy"):
            strategy_counts[str(candidate.get("strategy"))] += 1
        if candidate.get("source"):
            source_counts[str(candidate.get("source"))] += 1
        retrieved_asset_count += len((item.get("retrieval") or {}).get("results", []))

    return {
        "status": "complete" if records else "missing",
        "case_count": len(cases),
        "record_count": len(records),
        "strategy_counts": dict(sorted(strategy_counts.items())),
        "candidate_source_counts": dict(sorted(source_counts.items())),
        "retrieved_asset_count": retrieved_asset_count,
        "failure_case_count": sum(len(items) for items in failures_by_case.values()),
        "npu_verified_failure_case_count": sum(
            1 for items in failures_by_case.values() for item in items if item.get("npu_verified")
        ),
        "repair_record_count": sum(len(items) for items in repairs_by_case.values()),
        "example_cases": cases[:max_examples],
        "cases": cases,
        "evidence_boundary": (
            "This report explains Agent/RAG/Fixer behavior from metadata. It is AI-process evidence, not real NPU correctness/performance evidence."
        ),
    }


def render_agent_trace_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Agent Trace And RAG Evidence",
        "",
        f"- status: `{payload.get('status')}`",
        f"- case_count: {payload.get('case_count')}",
        f"- generation_record_count: {payload.get('record_count')}",
        f"- retrieved_asset_count: {payload.get('retrieved_asset_count')}",
        f"- strategy_counts: `{payload.get('strategy_counts')}`",
        f"- candidate_source_counts: `{payload.get('candidate_source_counts')}`",
        f"- failure_case_count: {payload.get('failure_case_count')}",
        f"- npu_verified_failure_case_count: {payload.get('npu_verified_failure_case_count')}",
        f"- repair_record_count: {payload.get('repair_record_count')}",
        "",
        "> Agent trace is process evidence. It must be paired with real NPU runner results before claiming correctness/performance.",
        "",
        "## Case Summary",
        "",
        "| case | candidates | strategies | retrieved_assets | failures | repairs | top_assets |",
        "| --- | ---: | --- | ---: | ---: | ---: | --- |",
    ]
    for item in payload.get("cases", []):
        top = ", ".join(asset.get("asset_id", "") for asset in item.get("top_assets", [])[:3])
        lines.append(
            "| "
            f"`{item.get('benchmark_id')}` | "
            f"{item.get('candidate_count')} | "
            f"`{','.join(item.get('strategies', []))}` | "
            f"{item.get('retrieved_asset_count')} | "
            f"{item.get('failure_case_count')} | "
            f"{item.get('repair_record_count')} | "
            f"{top} |"
        )

    lines.extend(["", "## Example Traces", ""])
    for item in payload.get("example_cases", []):
        trace = item.get("sample_trace", {})
        lines.extend(
            [
                f"### `{item.get('benchmark_id')}`",
                "",
                f"- op: `{item.get('op_name')}` / `{item.get('op_type')}` / `{item.get('dtype')}`",
                f"- sample_team: `{trace.get('team')}`",
                f"- sample_candidate: `{trace.get('candidate_id')}`",
                f"- strategy: `{trace.get('strategy')}`",
                f"- source: `{trace.get('source')}`",
                f"- written_file: `{trace.get('written_file')}`",
                f"- retrieval_result_count: {trace.get('retrieval_result_count')}",
                f"- code_line_count: {trace.get('code_line_count')}",
                f"- query_prefix: {trace.get('retrieval_query_prefix')}",
                "",
            ]
        )

    lines.extend(["", f"> {payload.get('evidence_boundary')}", ""])
    return "\n".join(lines)
