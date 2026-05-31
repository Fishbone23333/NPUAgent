from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable


CONTEXT_KEYS = (
    "benchmark_id",
    "candidate_id",
    "strategy",
    "team",
    "team_prefix",
    "candidate_index",
    "base_team",
    "target_team_prefix",
)


@dataclass
class AssetReference:
    asset_id: str
    asset_type: str
    path: str
    title: str
    score: float | None
    source_path: str
    benchmark_id: str | None = None
    candidate_id: str | None = None
    strategy: str | None = None
    team: str | None = None
    candidate_index: int | str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def scalar_context_value(value: Any) -> bool:
    return isinstance(value, (str, int, float, bool)) or value is None


def iter_asset_references(obj: Any, *, source_path: str, context: dict[str, Any] | None = None) -> Iterable[AssetReference]:
    active_context = dict(context or {})
    if isinstance(obj, dict):
        next_context = dict(active_context)
        for key in CONTEXT_KEYS:
            if key in obj and scalar_context_value(obj[key]):
                next_context[key] = obj[key]

        if obj.get("asset_id"):
            yield AssetReference(
                asset_id=str(obj.get("asset_id")),
                asset_type=str(obj.get("asset_type") or "unknown"),
                path=str(obj.get("path") or ""),
                title=str(obj.get("title") or obj.get("asset_id")),
                score=float(obj["score"]) if isinstance(obj.get("score"), (int, float)) else None,
                source_path=source_path,
                benchmark_id=as_optional_str(next_context.get("benchmark_id")),
                candidate_id=as_optional_str(next_context.get("candidate_id")),
                strategy=as_optional_str(next_context.get("strategy")),
                team=as_optional_str(next_context.get("team") or next_context.get("team_prefix")),
                candidate_index=next_context.get("candidate_index"),
            )

        for value in obj.values():
            yield from iter_asset_references(value, source_path=source_path, context=next_context)
    elif isinstance(obj, list):
        for item in obj:
            yield from iter_asset_references(item, source_path=source_path, context=active_context)


def as_optional_str(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def asset_index_lookup(asset_index: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not asset_index:
        return {}
    return {
        str(item.get("asset_id")): item
        for item in asset_index.get("documents", [])
        if item.get("asset_id")
    }


def summarize_references(references: list[AssetReference], asset_index: dict[str, Any] | None = None) -> dict[str, Any]:
    lookup = asset_index_lookup(asset_index)
    by_asset: dict[str, list[AssetReference]] = defaultdict(list)
    for reference in references:
        by_asset[reference.asset_id].append(reference)

    top_assets = []
    for asset_id, refs in by_asset.items():
        indexed = lookup.get(asset_id, {})
        scores = [ref.score for ref in refs if ref.score is not None]
        benchmarks = sorted({ref.benchmark_id for ref in refs if ref.benchmark_id})
        candidates = sorted({ref.candidate_id for ref in refs if ref.candidate_id})
        strategies = sorted({ref.strategy for ref in refs if ref.strategy})
        top_assets.append(
            {
                "asset_id": asset_id,
                "asset_type": refs[0].asset_type,
                "path": refs[0].path or indexed.get("path", ""),
                "title": refs[0].title or indexed.get("title", asset_id),
                "reference_count": len(refs),
                "benchmark_count": len(benchmarks),
                "candidate_count": len(candidates),
                "average_score": round(sum(scores) / len(scores), 2) if scores else None,
                "benchmarks": benchmarks,
                "strategies": strategies,
            }
        )
    top_assets.sort(key=lambda item: (-int(item["reference_count"]), str(item["asset_id"])))

    referenced_asset_ids = set(by_asset)
    indexed_asset_ids = set(lookup)
    return {
        "reference_count": len(references),
        "unique_asset_count": len(referenced_asset_ids),
        "unique_benchmark_count": len({ref.benchmark_id for ref in references if ref.benchmark_id}),
        "unique_candidate_count": len({ref.candidate_id for ref in references if ref.candidate_id}),
        "counts_by_type": dict(sorted(Counter(ref.asset_type for ref in references).items())),
        "counts_by_source": dict(sorted(Counter(ref.source_path for ref in references).items())),
        "counts_by_strategy": dict(sorted(Counter(ref.strategy or "unknown" for ref in references).items())),
        "counts_by_benchmark": dict(sorted(Counter(ref.benchmark_id or "unknown" for ref in references).items())),
        "top_assets": top_assets,
        "unreferenced_assets": sorted(indexed_asset_ids - referenced_asset_ids),
        "asset_index_document_count": len(indexed_asset_ids),
        "referenced_asset_index_count": len(indexed_asset_ids & referenced_asset_ids),
        "referenced_asset_index_rate": (
            len(indexed_asset_ids & referenced_asset_ids) / len(indexed_asset_ids) if indexed_asset_ids else 0.0
        ),
    }


def summarize_failure_and_repair_evidence(
    *,
    failure_library: dict[str, Any] | None = None,
    repair_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    failure_cases = list((failure_library or {}).get("cases", []))
    repair_teams = list((repair_metadata or {}).get("teams", []))
    repair_records = []
    for team in repair_teams:
        repair_records.extend(team.get("repairs", []))

    return {
        "failure_case_count": len(failure_cases),
        "npu_verified_failure_case_count": sum(1 for case in failure_cases if case.get("npu_verified")),
        "failure_error_type_counts": dict(sorted(Counter(case.get("error_type", "unknown") for case in failure_cases).items())),
        "prompt_hint_count": sum(1 for case in failure_cases if (case.get("fix_suggestion") or {}).get("prompt_hint")),
        "repair_team_count": len(repair_teams),
        "repair_record_count": len(repair_records),
        "repair_source_counts": dict(sorted(Counter(repair.get("source", "unknown") for repair in repair_records).items())),
        "repair_written_file_count": sum(len(team.get("written_files", [])) for team in repair_teams),
    }


def summarize_asset_usage(
    *,
    candidate_payloads: list[tuple[str, dict[str, Any]]],
    asset_index: dict[str, Any] | None = None,
    failure_library: dict[str, Any] | None = None,
    repair_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    references = []
    for source_path, payload in candidate_payloads:
        references.extend(iter_asset_references(payload, source_path=source_path))

    summary = summarize_references(references, asset_index=asset_index)
    return {
        "source_count": len(candidate_payloads),
        "sources": [source for source, _payload in candidate_payloads],
        **summary,
        "references": [reference.to_dict() for reference in references],
        "failure_and_repair_evidence": summarize_failure_and_repair_evidence(
            failure_library=failure_library,
            repair_metadata=repair_metadata,
        ),
    }


def format_rate(value: Any) -> str:
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def render_asset_usage_report(payload: dict[str, Any]) -> str:
    lines = [
        "# AI Asset Usage Report",
        "",
        "## Summary",
        "",
        f"- metadata_sources: {payload.get('source_count', 0)}",
        f"- asset_references: {payload.get('reference_count', 0)}",
        f"- unique_assets: {payload.get('unique_asset_count', 0)}",
        f"- unique_benchmarks: {payload.get('unique_benchmark_count', 0)}",
        f"- unique_candidates: {payload.get('unique_candidate_count', 0)}",
        f"- asset_index_coverage: {format_rate(payload.get('referenced_asset_index_rate'))}",
        "",
        "> This report proves which Prompt/Skill/doc assets were retrieved or attached in candidate metadata. It is usage evidence, not a substitute for real NPU correctness/performance.",
        "",
        "## Counts",
        "",
        f"- by_type: `{payload.get('counts_by_type', {})}`",
        f"- by_strategy: `{payload.get('counts_by_strategy', {})}`",
        f"- by_benchmark: `{payload.get('counts_by_benchmark', {})}`",
        "",
        "## Top Assets",
        "",
        "| asset | type | refs | benchmarks | candidates | avg_score |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for item in payload.get("top_assets", [])[:20]:
        avg_score = "" if item.get("average_score") is None else item.get("average_score")
        lines.append(
            "| "
            f"`{item.get('asset_id')}` | "
            f"{item.get('asset_type')} | "
            f"{item.get('reference_count')} | "
            f"{item.get('benchmark_count')} | "
            f"{item.get('candidate_count')} | "
            f"{avg_score} |"
        )

    evidence = payload.get("failure_and_repair_evidence", {})
    lines.extend(
        [
            "",
            "## Failure And Repair Evidence",
            "",
            f"- failure_case_count: {evidence.get('failure_case_count', 0)}",
            f"- npu_verified_failure_case_count: {evidence.get('npu_verified_failure_case_count', 0)}",
            f"- failure_error_type_counts: `{evidence.get('failure_error_type_counts', {})}`",
            f"- prompt_hint_count: {evidence.get('prompt_hint_count', 0)}",
            f"- repair_team_count: {evidence.get('repair_team_count', 0)}",
            f"- repair_record_count: {evidence.get('repair_record_count', 0)}",
            f"- repair_source_counts: `{evidence.get('repair_source_counts', {})}`",
            f"- repair_written_file_count: {evidence.get('repair_written_file_count', 0)}",
            "",
            "## Unreferenced Indexed Assets",
            "",
        ]
    )
    unreferenced = payload.get("unreferenced_assets", [])
    if unreferenced:
        for asset_id in unreferenced[:50]:
            lines.append(f"- `{asset_id}`")
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)
