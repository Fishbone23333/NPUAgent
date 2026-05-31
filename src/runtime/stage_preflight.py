from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class CommandRecord:
    name: str
    command: list[str]
    returncode: int | None
    stdout: str = ""
    stderr: str = ""
    skipped: bool = False

    @property
    def passed(self) -> bool:
        return self.skipped or self.returncode == 0

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["passed"] = self.passed
        return payload


@dataclass
class GateRecord:
    name: str
    passed: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def candidate_team_names(team_prefix: str, candidate_count: int) -> list[str]:
    return [f"{team_prefix}_cand{index}" for index in range(1, candidate_count + 1)]


def expected_package_paths(submissions_dir: Path, team_prefix: str, candidate_count: int) -> list[Path]:
    return [submissions_dir / f"{team}.tar.gz" for team in candidate_team_names(team_prefix, candidate_count)]


def is_npu_device(value: Any) -> bool:
    device = str(value or "").lower()
    return any(token in device for token in ("npu", "ascend", "910", "310"))


def evaluate_project_status(payload: dict[str, Any] | None, *, report_text: str = "") -> list[GateRecord]:
    if not payload:
        return [GateRecord("project_status_available", False, "project status payload is missing")]

    manifest = payload.get("manifest", {})
    assets = payload.get("assets", {})
    candidate_group = payload.get("candidate_group", {})
    runner_device = payload.get("runner_device")
    npu_verified = bool(payload.get("npu_verified"))
    candidate_group_npu_verified = bool(candidate_group.get("npu_verified"))
    candidate_group_devices = candidate_group.get("devices", []) or []

    gates = [
        GateRecord(
            "benchmark_manifest_ready",
            int(manifest.get("task_count") or 0) > 0,
            f"task_count={manifest.get('task_count')}",
        ),
        GateRecord(
            "asset_index_ready",
            int(assets.get("document_count") or 0) > 0,
            f"document_count={assets.get('document_count')}",
        ),
        GateRecord(
            "candidate_group_summary_available",
            bool(candidate_group.get("available")),
            f"team_prefix={candidate_group.get('team_prefix')} task_count={candidate_group.get('task_count')}",
        ),
    ]

    runner_device_ok = (not npu_verified) or is_npu_device(runner_device)
    candidate_group_device_ok = (not candidate_group_npu_verified) or (
        bool(candidate_group_devices) and all(is_npu_device(device) for device in candidate_group_devices)
    )
    gates.append(
        GateRecord(
            "npu_verification_boundary_consistent",
            runner_device_ok and candidate_group_device_ok,
            f"runner_device={runner_device} npu_verified={npu_verified} "
            f"candidate_group_devices={candidate_group_devices} "
            f"candidate_group_npu_verified={candidate_group_npu_verified}",
        )
    )

    if not npu_verified:
        gates.append(
            GateRecord(
                "unverified_report_warning_present",
                "不能作为比赛真实正确性或性能成绩" in report_text and "NPU 真实验证：未完成" in report_text,
                "report must explicitly warn when no real NPU runner result is available",
            )
        )

    return gates


def evaluate_package_presence(paths: list[Path]) -> list[GateRecord]:
    return [
        GateRecord(
            "package_exists",
            path.exists(),
            str(path),
        )
        for path in paths
    ]


def build_preflight_payload(
    *,
    commands: list[CommandRecord],
    gates: list[GateRecord],
    team_prefix: str,
    candidate_count: int,
) -> dict[str, Any]:
    command_payload = [record.to_dict() for record in commands]
    gate_payload = [record.to_dict() for record in gates]
    passed = all(record["passed"] for record in command_payload) and all(record["passed"] for record in gate_payload)
    return {
        "stage": "A",
        "description": "Local preflight before Ascend NPU cloud runner validation.",
        "team_prefix": team_prefix,
        "candidate_count": candidate_count,
        "passed": passed,
        "commands": command_payload,
        "gates": gate_payload,
    }


def render_preflight_markdown(payload: dict[str, Any]) -> str:
    status = "通过" if payload.get("passed") else "未通过"
    lines = [
        "# Stage A Preflight Report",
        "",
        f"- overall: `{status}`",
        f"- team_prefix: `{payload.get('team_prefix')}`",
        f"- candidate_count: `{payload.get('candidate_count')}`",
        "",
        "## Commands",
        "",
        "| name | status | returncode |",
        "| --- | --- | --- |",
    ]
    for record in payload.get("commands", []):
        if record.get("skipped"):
            command_status = "skipped"
        else:
            command_status = "pass" if record.get("passed") else "fail"
        lines.append(f"| `{record.get('name')}` | {command_status} | `{record.get('returncode')}` |")

    lines.extend(["", "## Gates", "", "| name | status | detail |", "| --- | --- | --- |"])
    for record in payload.get("gates", []):
        gate_status = "pass" if record.get("passed") else "fail"
        detail = str(record.get("detail", "")).replace("|", "\\|")
        lines.append(f"| `{record.get('name')}` | {gate_status} | {detail} |")

    lines.extend(
        [
            "",
            "## Next Step",
            "",
            "如果本地预检通过，下一步是在昇腾 NPU 云资源上运行 `docs/npu_cloud_runbook.md` 中的候选组 smoke test 和正式 runner。",
            "",
        ]
    )
    return "\n".join(lines)
