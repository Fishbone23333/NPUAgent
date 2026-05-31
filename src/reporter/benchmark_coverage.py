from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agents.rule_based_templates import supported_benchmark_ids, supported_strategy_keys


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def case_file_count(team_dir: Path) -> int:
    if not team_dir.exists():
        return 0
    return len([path for path in team_dir.rglob("*.py") if path.name != "__init__.py"])


def unique_strings(items: list[Any]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for item in items:
        value = str(item)
        if value in seen:
            continue
        seen.add(value)
        unique.append(value)
    return unique


def selected_cases_from_metadata(metadata: dict[str, Any] | None) -> tuple[list[str], str]:
    payload = metadata or {}
    selected_cases = unique_strings(payload.get("selected_cases", []))
    if selected_cases:
        return selected_cases, "selected_cases"

    generated_cases: list[Any] = []
    for team in payload.get("teams", []):
        generated_cases.extend(team.get("generated_cases", []))
    if generated_cases:
        return unique_strings(generated_cases), "teams.generated_cases"

    return [], "missing"


def build_benchmark_coverage_report(
    *,
    manifest: dict[str, Any],
    candidate_group_metadata: dict[str, Any] | None,
    submissions_dir: Path,
    team_prefix: str = "rag_agent",
    candidate_count: int = 4,
) -> dict[str, Any]:
    manifest_ids = [str(task["benchmark_id"]) for task in manifest.get("tasks", [])]
    manifest_set = set(manifest_ids)
    template_set = set(supported_benchmark_ids())
    strategy_counts: dict[str, int] = {benchmark_id: 0 for benchmark_id in manifest_ids}
    for benchmark_id, _strategy in supported_strategy_keys():
        strategy_counts[benchmark_id] = strategy_counts.get(benchmark_id, 0) + 1

    metadata_selected, metadata_selected_source = selected_cases_from_metadata(candidate_group_metadata)
    packages = (candidate_group_metadata or {}).get("packages", [])
    validation_by_team = {
        str(item.get("team")): (item.get("validation") or {}).get("status")
        for item in packages
    }

    teams: list[dict[str, Any]] = []
    for index in range(1, candidate_count + 1):
        team_name = f"{team_prefix}_cand{index}"
        team_dir = submissions_dir / team_name
        meta = load_json_if_exists(team_dir / "meta.json") or {}
        generated_cases = [str(item) for item in meta.get("generated_cases", [])]
        teams.append(
            {
                "team": team_name,
                "candidate_index": index,
                "exists": team_dir.exists(),
                "case_file_count": case_file_count(team_dir),
                "generated_case_count": len(generated_cases),
                "missing_manifest_cases": sorted(manifest_set - set(generated_cases)),
                "extra_cases": sorted(set(generated_cases) - manifest_set),
                "validation_status": validation_by_team.get(team_name),
                "package_exists": (submissions_dir / f"{team_name}.tar.gz").exists(),
            }
        )

    missing_templates = sorted(manifest_set - template_set)
    extra_templates = sorted(template_set - manifest_set)
    missing_metadata_cases = sorted(manifest_set - set(metadata_selected))
    teams_ready = all(
        item["exists"]
        and item["package_exists"]
        and item["case_file_count"] >= len(manifest_ids)
        and not item["missing_manifest_cases"]
        and item["validation_status"] == "pass"
        for item in teams
    )
    strategy_ready = all(strategy_counts.get(benchmark_id, 0) >= candidate_count for benchmark_id in manifest_ids)
    coverage_ready = (
        not missing_templates
        and not missing_metadata_cases
        and teams_ready
        and strategy_ready
        and len(manifest_ids) > 0
    )

    return {
        "status": "complete" if coverage_ready else "partial",
        "team_prefix": team_prefix,
        "candidate_count": candidate_count,
        "manifest_task_count": len(manifest_ids),
        "template_covered_count": len(manifest_set & template_set),
        "template_coverage_rate": (len(manifest_set & template_set) / len(manifest_ids)) if manifest_ids else 0.0,
        "missing_template_cases": missing_templates,
        "extra_template_cases": extra_templates,
        "strategy_counts": dict(sorted(strategy_counts.items())),
        "strategy_ready": strategy_ready,
        "candidate_group_selected_count": len(metadata_selected),
        "candidate_group_selected_source": metadata_selected_source,
        "missing_metadata_cases": missing_metadata_cases,
        "teams_ready": teams_ready,
        "coverage_ready": coverage_ready,
        "teams": teams,
        "evidence_boundary": (
            "This coverage report proves static generation/package coverage only. It does not prove real NPU correctness "
            "or performance until official runner evidence is accepted."
        ),
    }


def render_benchmark_coverage_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Benchmark Generation Coverage",
        "",
        f"- status: `{payload.get('status')}`",
        f"- team_prefix: `{payload.get('team_prefix')}`",
        f"- candidate_count: {payload.get('candidate_count')}",
        f"- manifest_task_count: {payload.get('manifest_task_count')}",
        f"- template_covered_count: {payload.get('template_covered_count')}",
        f"- template_coverage_rate: {float(payload.get('template_coverage_rate') or 0.0):.2f}",
        f"- candidate_group_selected_count: {payload.get('candidate_group_selected_count')}",
        f"- candidate_group_selected_source: `{payload.get('candidate_group_selected_source')}`",
        f"- strategy_ready: `{payload.get('strategy_ready')}`",
        f"- teams_ready: `{payload.get('teams_ready')}`",
        f"- coverage_ready: `{payload.get('coverage_ready')}`",
        "",
        "> Static coverage is necessary for cloud readiness, but it is not competition correctness/performance evidence.",
        "",
        "## Missing Template Cases",
        "",
    ]
    missing_templates = payload.get("missing_template_cases", [])
    if missing_templates:
        for case_id in missing_templates:
            lines.append(f"- `{case_id}`")
    else:
        lines.append("- none")

    lines.extend(["", "## Candidate Teams", "", "| team | files | generated | validation | package | missing |", "| --- | ---: | ---: | --- | --- | --- |"])
    for item in payload.get("teams", []):
        missing = ",".join(item.get("missing_manifest_cases", [])) or "none"
        lines.append(
            "| "
            f"`{item.get('team')}` | "
            f"{item.get('case_file_count')} | "
            f"{item.get('generated_case_count')} | "
            f"`{item.get('validation_status')}` | "
            f"{item.get('package_exists')} | "
            f"{missing} |"
        )

    lines.extend(["", "## Strategy Counts", "", "| case | strategies |", "| --- | ---: |"])
    for case_id, count in payload.get("strategy_counts", {}).items():
        lines.append(f"| `{case_id}` | {count} |")

    lines.extend(["", f"> {payload.get('evidence_boundary')}", ""])
    return "\n".join(lines)
