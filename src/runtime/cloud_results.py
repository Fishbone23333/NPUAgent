from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from benchmark.candidate_groups import load_candidate_group_reports, summarize_candidate_group


ACCEPTED_STATUS = "accepted_for_competition_metrics"
PARTIAL_STATUS = "partial_npu_evidence"
WEAK_STATUS = "weak_or_local_evidence"

CORRECTNESS_METRIC_FIELDS = ["correct_i", "max_abs_error", "max_rel_error"]
PERFORMANCE_METRIC_FIELDS = ["latency_ms", "baseline_latency_ms", "speedup_i"]


@dataclass(frozen=True)
class EvidenceCheck:
    name: str
    passed: bool
    detail: str
    final_gate: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def is_npu_device(value: Any) -> bool:
    device = str(value or "").lower()
    return any(token in device for token in ("npu", "ascend", "910", "310"))


def environment_ready(environment: dict[str, Any] | None) -> bool:
    if not environment:
        return False
    npu = environment.get("npu", {})
    modules = environment.get("modules", {})
    return bool(
        environment.get("ready_for_official_runner")
        and npu.get("torch_npu_available")
        and (npu.get("device_count") or 0) > 0
        and (modules.get("torch_npu") or {}).get("available")
    )


def runner_report_schema_ok(report: dict[str, Any]) -> bool:
    has_cases = isinstance(report.get("cases"), list) or isinstance(report.get("candidate_results"), list)
    return bool(
        report.get("team_name")
        and report.get("device")
        and has_cases
        and isinstance(report.get("summary"), dict)
    )


def candidate_reports_ready(reports: list[dict[str, Any]], *, candidate_count: int) -> bool:
    return len(reports) == candidate_count and all(
        not report.get("missing")
        and runner_report_schema_ok(report)
        and is_npu_device(report.get("device"))
        and len(report.get("candidate_results", [])) > 0
        for report in reports
    )


def group_summary_ready(summary: dict[str, Any], *, min_task_count: int) -> bool:
    return bool(
        summary.get("npu_verified")
        and not summary.get("missing_teams")
        and int(summary.get("task_count") or 0) >= min_task_count
        and int(summary.get("candidate_count") or 0) > 0
    )


def build_metric_quality(reports: list[dict[str, Any]]) -> dict[str, Any]:
    checked_case_count = 0
    correct_case_count = 0
    missing_correctness: list[dict[str, Any]] = []
    missing_performance: list[dict[str, Any]] = []

    for report in reports:
        team = report.get("candidate_team_name") or report.get("team_name")
        if report.get("missing"):
            continue
        for item in report.get("candidate_results", []):
            checked_case_count += 1
            correctness_missing = [field for field in CORRECTNESS_METRIC_FIELDS if item.get(field) is None]
            if correctness_missing:
                missing_correctness.append(
                    {
                        "team_name": team,
                        "benchmark_id": item.get("benchmark_id"),
                        "candidate_id": item.get("candidate_id"),
                        "missing_fields": correctness_missing,
                    }
                )

            if item.get("correct_i") is True:
                correct_case_count += 1
                performance_missing = [field for field in PERFORMANCE_METRIC_FIELDS if item.get(field) is None]
                if performance_missing:
                    missing_performance.append(
                        {
                            "team_name": team,
                            "benchmark_id": item.get("benchmark_id"),
                            "candidate_id": item.get("candidate_id"),
                            "missing_fields": performance_missing,
                        }
                    )

    return {
        "checked_case_count": checked_case_count,
        "correct_case_count": correct_case_count,
        "missing_correctness_count": len(missing_correctness),
        "missing_performance_count": len(missing_performance),
        "correctness_metrics_complete": checked_case_count > 0 and not missing_correctness,
        "performance_metrics_complete_for_correct": not missing_performance,
        "missing_correctness": missing_correctness,
        "missing_performance": missing_performance,
        "required_correctness_fields": CORRECTNESS_METRIC_FIELDS,
        "required_performance_fields_for_correct": PERFORMANCE_METRIC_FIELDS,
    }


def build_cloud_result_verification(
    *,
    environment: dict[str, Any] | None,
    runner_dir: Path,
    team_prefix: str,
    candidate_count: int = 4,
    min_task_count: int = 1,
) -> dict[str, Any]:
    reports = load_candidate_group_reports(runner_dir, team_prefix=team_prefix, candidate_count=candidate_count)
    summary = summarize_candidate_group(reports)
    devices = summary.get("devices", [])
    missing_teams = summary.get("missing_teams", [])
    env_ready = environment_ready(environment)
    reports_ready = candidate_reports_ready(reports, candidate_count=candidate_count)
    summary_ready = group_summary_ready(summary, min_task_count=min_task_count)
    metric_quality = build_metric_quality(reports)

    checks = [
        EvidenceCheck(
            "environment_ready_for_official_runner",
            env_ready,
            (
                f"ready_for_official_runner={(environment or {}).get('ready_for_official_runner')} "
                f"torch_npu_available={((environment or {}).get('npu') or {}).get('torch_npu_available')} "
                f"device_count={((environment or {}).get('npu') or {}).get('device_count')}"
            ),
            final_gate=True,
        ),
        EvidenceCheck(
            "candidate_runner_json_complete",
            reports_ready,
            f"candidate_count={candidate_count} missing_teams={missing_teams} devices={devices}",
            final_gate=True,
        ),
        EvidenceCheck(
            "candidate_group_summary_npu_verified",
            bool(summary.get("npu_verified")),
            f"npu_verified={summary.get('npu_verified')} devices={devices}",
            final_gate=True,
        ),
        EvidenceCheck(
            "candidate_group_has_required_task_count",
            int(summary.get("task_count") or 0) >= min_task_count,
            f"task_count={summary.get('task_count')} min_task_count={min_task_count}",
            final_gate=True,
        ),
        EvidenceCheck(
            "candidate_group_has_no_missing_teams",
            not missing_teams,
            f"missing_teams={missing_teams}",
            final_gate=True,
        ),
        EvidenceCheck(
            "runner_correctness_metrics_complete",
            bool(metric_quality["correctness_metrics_complete"]),
            (
                f"checked_case_count={metric_quality['checked_case_count']} "
                f"missing_correctness_count={metric_quality['missing_correctness_count']} "
                f"required_fields={metric_quality['required_correctness_fields']}"
            ),
            final_gate=True,
        ),
        EvidenceCheck(
            "runner_performance_metrics_complete_for_correct",
            bool(metric_quality["performance_metrics_complete_for_correct"]),
            (
                f"correct_case_count={metric_quality['correct_case_count']} "
                f"missing_performance_count={metric_quality['missing_performance_count']} "
                f"required_fields={metric_quality['required_performance_fields_for_correct']}"
            ),
            final_gate=True,
        ),
    ]
    final_gates_open = [check.to_dict() for check in checks if check.final_gate and not check.passed]

    if not final_gates_open:
        status = ACCEPTED_STATUS
    elif any(is_npu_device(device) for device in devices) or env_ready:
        status = PARTIAL_STATUS
    else:
        status = WEAK_STATUS

    return {
        "status": status,
        "team_prefix": team_prefix,
        "candidate_count": candidate_count,
        "runner_dir": str(runner_dir),
        "min_task_count": min_task_count,
        "accepted_for_competition_metrics": status == ACCEPTED_STATUS,
        "checks": [check.to_dict() for check in checks],
        "final_gates_open": final_gates_open,
        "environment_ready": env_ready,
        "summary": {
            "task_count": summary.get("task_count", 0),
            "candidate_count": summary.get("candidate_count", 0),
            "task_pass_at_4": summary.get("task_pass_at_4", 0.0),
            "task_fast_1_0": summary.get("task_fast_1_0", 0.0),
            "task_fast_1_1": summary.get("task_fast_1_1", 0.0),
            "task_fast_1_2": summary.get("task_fast_1_2", 0.0),
            "devices": devices,
            "npu_verified": summary.get("npu_verified", False),
            "missing_teams": missing_teams,
        },
        "metric_quality": metric_quality,
        "candidate_reports": [
            {
                "team_name": report.get("team_name"),
                "candidate_team_name": report.get("candidate_team_name"),
                "candidate_index": report.get("candidate_index"),
                "device": report.get("device"),
                "missing": bool(report.get("missing")),
                "case_count": len(report.get("candidate_results", [])),
                "schema_ok": runner_report_schema_ok(report),
                "missing_correctness_metric_count": sum(
                    1
                    for item in report.get("candidate_results", [])
                    if any(item.get(field) is None for field in CORRECTNESS_METRIC_FIELDS)
                ),
                "missing_performance_metric_count": sum(
                    1
                    for item in report.get("candidate_results", [])
                    if item.get("correct_i") is True
                    and any(item.get(field) is None for field in PERFORMANCE_METRIC_FIELDS)
                ),
            }
            for report in reports
        ],
        "npu_score_boundary": (
            "Only accepted_for_competition_metrics results should be used in Pass@4, speedup_i, fast_p, project book, "
            "or answer slides. CPU fixtures, dry-runs, and device-only weak evidence are engineering checks only."
        ),
    }


def format_rate(value: Any) -> str:
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def render_cloud_result_verification(payload: dict[str, Any]) -> str:
    summary = payload.get("summary", {})
    lines = [
        "# NPU Cloud Result Verification",
        "",
        f"- status: `{payload.get('status')}`",
        f"- accepted_for_competition_metrics: `{payload.get('accepted_for_competition_metrics')}`",
        f"- team_prefix: `{payload.get('team_prefix')}`",
        f"- runner_dir: `{payload.get('runner_dir')}`",
        f"- min_task_count: {payload.get('min_task_count')}",
        "",
        "> This report is a gatekeeper: only accepted results should be used as real NPU correctness/performance evidence.",
        "",
        "## Summary",
        "",
        f"- devices: `{summary.get('devices', [])}`",
        f"- npu_verified: `{summary.get('npu_verified', False)}`",
        f"- task_count: {summary.get('task_count', 0)}",
        f"- candidate_count: {summary.get('candidate_count', 0)}",
        f"- task Pass@4: {format_rate(summary.get('task_pass_at_4'))}",
        f"- task fast_1.0: {format_rate(summary.get('task_fast_1_0'))}",
        f"- task fast_1.1: {format_rate(summary.get('task_fast_1_1'))}",
        f"- task fast_1.2: {format_rate(summary.get('task_fast_1_2'))}",
        "",
        "## Checks",
        "",
        "| check | status | detail |",
        "| --- | --- | --- |",
    ]
    for check in payload.get("checks", []):
        status = "pass" if check.get("passed") else "fail"
        detail = str(check.get("detail", "")).replace("|", "\\|")
        lines.append(f"| `{check.get('name')}` | {status} | {detail} |")

    lines.extend(["", "## Candidate Reports", "", "| team | device | cases | schema | missing |", "| --- | --- | ---: | --- | --- |"])
    for report in payload.get("candidate_reports", []):
        lines.append(
            "| "
            f"`{report.get('candidate_team_name') or report.get('team_name')}` | "
            f"`{report.get('device')}` | "
            f"{report.get('case_count')} | "
            f"{report.get('schema_ok')} | "
            f"{report.get('missing')} |"
        )

    metric_quality = payload.get("metric_quality", {})
    lines.extend(
        [
            "",
            "## Metric Quality",
            "",
            f"- checked_case_count: {metric_quality.get('checked_case_count', 0)}",
            f"- correct_case_count: {metric_quality.get('correct_case_count', 0)}",
            f"- correctness_metrics_complete: `{metric_quality.get('correctness_metrics_complete', False)}`",
            f"- performance_metrics_complete_for_correct: `{metric_quality.get('performance_metrics_complete_for_correct', False)}`",
            f"- missing_correctness_count: {metric_quality.get('missing_correctness_count', 0)}",
            f"- missing_performance_count: {metric_quality.get('missing_performance_count', 0)}",
            "",
        ]
    )
    if metric_quality.get("missing_correctness"):
        lines.extend(["### Missing Correctness Metrics", "", "| team | benchmark | candidate | missing_fields |", "| --- | --- | --- | --- |"])
        for item in metric_quality.get("missing_correctness", []):
            lines.append(
                "| "
                f"`{item.get('team_name')}` | "
                f"`{item.get('benchmark_id')}` | "
                f"`{item.get('candidate_id')}` | "
                f"`{item.get('missing_fields')}` |"
            )
        lines.append("")
    if metric_quality.get("missing_performance"):
        lines.extend(["### Missing Performance Metrics", "", "| team | benchmark | candidate | missing_fields |", "| --- | --- | --- | --- |"])
        for item in metric_quality.get("missing_performance", []):
            lines.append(
                "| "
                f"`{item.get('team_name')}` | "
                f"`{item.get('benchmark_id')}` | "
                f"`{item.get('candidate_id')}` | "
                f"`{item.get('missing_fields')}` |"
            )
        lines.append("")

    lines.extend(["", "## Open Final Gates", ""])
    open_gates = payload.get("final_gates_open", [])
    if open_gates:
        for gate in open_gates:
            lines.append(f"- `{gate.get('name')}`: {gate.get('detail')}")
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)
