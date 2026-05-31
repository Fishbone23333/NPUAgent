from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from benchmark.candidate_groups import load_candidate_group_reports, render_candidate_group_summary, summarize_candidate_group
from benchmark.failure_cases import build_failure_library, extract_failure_cases, render_failure_case_markdown, render_failure_library_report
from benchmark.manifest import load_manifest
from reporter.project_status import build_project_status, load_json_if_exists, render_project_status_report
from runtime.cloud_results import build_cloud_result_verification, load_json_if_exists as load_runtime_json, render_cloud_result_verification


@dataclass(frozen=True)
class WrittenArtifact:
    name: str
    path: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def write_json(path: Path, payload: dict[str, Any]) -> WrittenArtifact:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return WrittenArtifact(name=path.stem, path=str(path))


def write_text(path: Path, text: str) -> WrittenArtifact:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return WrittenArtifact(name=path.stem, path=str(path))


def export_failures_from_summary(
    *,
    group_summary: dict[str, Any],
    manifest: dict[str, Any],
    source_path: Path,
    json_dir: Path,
    docs_dir: Path,
    library_output: Path,
    report_output: Path,
) -> tuple[dict[str, Any], list[WrittenArtifact]]:
    tasks_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    cases = extract_failure_cases(group_summary, tasks_by_id=tasks_by_id, source_path=source_path)
    library = build_failure_library(cases)
    artifacts: list[WrittenArtifact] = []

    json_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)
    for case in cases:
        artifacts.append(write_json(json_dir / f"{case['case_id']}.json", case))
        artifacts.append(write_text(docs_dir / f"{case['case_id']}.md", render_failure_case_markdown(case)))

    artifacts.append(write_json(library_output, library))
    artifacts.append(write_text(report_output, render_failure_library_report(library)))
    return library, artifacts


def render_cloud_return_report(payload: dict[str, Any]) -> str:
    verification = payload.get("verification", {})
    group_summary = payload.get("group_summary", {})
    failure_library = payload.get("failure_library", {})
    lines = [
        "# NPU Cloud Return Processing",
        "",
        f"- status: `{payload.get('status')}`",
        f"- team_prefix: `{payload.get('team_prefix')}`",
        f"- runner_dir: `{payload.get('runner_dir')}`",
        f"- accepted_for_competition_metrics: `{verification.get('accepted_for_competition_metrics')}`",
        f"- task_count: {group_summary.get('task_count', 0)}",
        f"- task Pass@4: {float(group_summary.get('task_pass_at_4') or 0.0):.2f}",
        f"- task fast_1.0: {float(group_summary.get('task_fast_1_0') or 0.0):.2f}",
        f"- failure_case_count: {failure_library.get('case_count', 0)}",
        f"- npu_verified_failure_count: {failure_library.get('npu_verified_count', 0)}",
        "",
        "> This processing report does not make weak evidence valid. Use `accepted_for_competition_metrics=true` before citing competition scores.",
        "",
        "## Artifacts",
        "",
    ]
    for artifact in payload.get("artifacts", []):
        lines.append(f"- `{artifact.get('path')}`")

    lines.extend(["", "## Open Verification Gates", ""])
    open_gates = verification.get("final_gates_open", [])
    if open_gates:
        for gate in open_gates:
            lines.append(f"- `{gate.get('name')}`: {gate.get('detail')}")
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


def process_cloud_return(
    *,
    root: Path,
    manifest_path: Path,
    runner_dir: Path,
    environment_path: Path,
    team_prefix: str,
    candidate_count: int = 4,
    min_task_count: int = 6,
    group_metrics_output: Path,
    group_report_output: Path,
    verification_json_output: Path,
    verification_report_output: Path,
    failure_json_dir: Path,
    failure_docs_dir: Path,
    failure_library_output: Path,
    failure_report_output: Path,
    project_status_json: Path,
    project_status_report: Path,
    return_json_output: Path,
    return_report_output: Path,
) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    reports = load_candidate_group_reports(runner_dir, team_prefix=team_prefix, candidate_count=candidate_count)
    group_summary = summarize_candidate_group(reports)
    artifacts: list[WrittenArtifact] = []

    artifacts.append(write_json(group_metrics_output, group_summary))
    artifacts.append(write_text(group_report_output, render_candidate_group_summary(group_summary)))

    environment = load_runtime_json(environment_path)
    verification = build_cloud_result_verification(
        environment=environment,
        runner_dir=runner_dir,
        team_prefix=team_prefix,
        candidate_count=candidate_count,
        min_task_count=min_task_count,
    )
    artifacts.append(write_json(verification_json_output, verification))
    artifacts.append(write_text(verification_report_output, render_cloud_result_verification(verification)))

    failure_library, failure_artifacts = export_failures_from_summary(
        group_summary=group_summary,
        manifest=manifest,
        source_path=group_metrics_output,
        json_dir=failure_json_dir,
        docs_dir=failure_docs_dir,
        library_output=failure_library_output,
        report_output=failure_report_output,
    )
    artifacts.extend(failure_artifacts)

    project_status = build_project_status(
        manifest=manifest,
        dry_run_metrics=load_json_if_exists(root / "outputs" / "metrics" / "candidate_dry_run.json"),
        runner_metrics=None,
        fix_plan=None,
        asset_index=load_json_if_exists(root / "data" / "asset_index.json"),
        submissions_dir=root / "outputs" / "submissions",
        candidate_group_metrics=group_summary,
    )
    artifacts.append(write_json(project_status_json, project_status))
    artifacts.append(write_text(project_status_report, render_project_status_report(project_status)))

    status = (
        "accepted_for_competition_metrics"
        if verification.get("accepted_for_competition_metrics")
        else "processed_but_not_competition_evidence"
    )
    payload = {
        "status": status,
        "team_prefix": team_prefix,
        "runner_dir": str(runner_dir),
        "environment_path": str(environment_path),
        "group_summary": {
            "task_count": group_summary.get("task_count", 0),
            "candidate_count": group_summary.get("candidate_count", 0),
            "task_pass_at_4": group_summary.get("task_pass_at_4", 0.0),
            "task_fast_1_0": group_summary.get("task_fast_1_0", 0.0),
            "task_fast_1_1": group_summary.get("task_fast_1_1", 0.0),
            "task_fast_1_2": group_summary.get("task_fast_1_2", 0.0),
            "devices": group_summary.get("devices", []),
            "npu_verified": group_summary.get("npu_verified", False),
        },
        "verification": verification,
        "failure_library": {
            "case_count": failure_library.get("case_count", 0),
            "npu_verified_count": failure_library.get("npu_verified_count", 0),
            "error_type_counts": failure_library.get("error_type_counts", {}),
        },
        "artifacts": [artifact.to_dict() for artifact in artifacts],
    }
    artifacts.append(write_json(return_json_output, payload))
    artifacts.append(write_text(return_report_output, render_cloud_return_report(payload)))
    payload["artifacts"] = [artifact.to_dict() for artifact in artifacts]
    return payload
