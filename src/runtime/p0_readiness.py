from __future__ import annotations

import hashlib
import json
import tarfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


DEFAULT_P0_TASK_IDS = [
    "t1_fused_silu_and_mul",
    "t1_gelu",
    "t1_matmul_basic",
    "t1_matmul_biasadd",
    "t1_sigmoid_scale_sum",
    "t1_softmax",
]


@dataclass(frozen=True)
class FileCheck:
    benchmark_id: str
    relative_path: str
    exists: bool
    has_model_new: bool
    has_forward: bool
    size_bytes: int

    @property
    def passed(self) -> bool:
        return self.exists and self.has_model_new and self.has_forward

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["passed"] = self.passed
        return payload


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def candidate_team_name(prefix: str, index: int) -> str:
    return f"{prefix}_cand{index}"


def expected_case_relative_path(task: dict[str, Any]) -> Path:
    return Path(str(task["tier"])) / f"{task['op_name']}.py"


def inspect_case_file(team_dir: Path, task: dict[str, Any]) -> FileCheck:
    relative = expected_case_relative_path(task)
    path = team_dir / relative
    if not path.exists():
        return FileCheck(
            benchmark_id=task["benchmark_id"],
            relative_path=relative.as_posix(),
            exists=False,
            has_model_new=False,
            has_forward=False,
            size_bytes=0,
        )
    text = path.read_text(encoding="utf-8", errors="ignore")
    return FileCheck(
        benchmark_id=task["benchmark_id"],
        relative_path=relative.as_posix(),
        exists=True,
        has_model_new="class ModelNew" in text,
        has_forward="def forward" in text,
        size_bytes=path.stat().st_size,
    )


def tar_contains_required_files(package_path: Path, team: str, required_paths: list[Path]) -> tuple[bool, list[str]]:
    if not package_path.exists():
        return False, [f"{team}.tar.gz"]
    try:
        with tarfile.open(package_path, "r:gz") as archive:
            names = set(archive.getnames())
    except tarfile.TarError:
        return False, [f"{team}.tar.gz:invalid_tar"]

    expected = [f"{team}/meta.json", *[f"{team}/{path.as_posix()}" for path in required_paths]]
    missing = [path for path in expected if path not in names]
    return not missing, missing


def inspect_team(
    *,
    submissions_dir: Path,
    team: str,
    tasks: list[dict[str, Any]],
) -> dict[str, Any]:
    team_dir = submissions_dir / team
    package_path = submissions_dir / f"{team}.tar.gz"
    meta_path = team_dir / "meta.json"
    file_checks = [inspect_case_file(team_dir, task) for task in tasks]
    required_paths = [expected_case_relative_path(task) for task in tasks]
    package_complete, package_missing = tar_contains_required_files(package_path, team, required_paths)
    meta = load_json(meta_path) if meta_path.exists() else {}
    passed = (
        team_dir.exists()
        and meta_path.exists()
        and package_path.exists()
        and package_complete
        and all(check.passed for check in file_checks)
    )
    return {
        "team": team,
        "team_dir": str(team_dir),
        "team_dir_exists": team_dir.exists(),
        "meta_exists": meta_path.exists(),
        "meta": meta,
        "package": str(package_path),
        "package_exists": package_path.exists(),
        "package_sha256": sha256_file(package_path) if package_path.exists() else None,
        "package_complete": package_complete,
        "package_missing": package_missing,
        "file_checks": [check.to_dict() for check in file_checks],
        "ready": passed,
    }


def build_p0_readiness(
    *,
    manifest: dict[str, Any],
    submissions_dir: Path,
    team_prefixes: list[str] | None = None,
    candidate_count: int = 4,
    p0_task_ids: list[str] | None = None,
) -> dict[str, Any]:
    active_prefixes = team_prefixes or ["rag_agent", "rag_agent_repaired_group"]
    active_task_ids = p0_task_ids or DEFAULT_P0_TASK_IDS
    task_lookup = {task["benchmark_id"]: task for task in manifest.get("tasks", [])}
    tasks = [task_lookup[task_id] for task_id in active_task_ids if task_id in task_lookup]
    missing_manifest_tasks = [task_id for task_id in active_task_ids if task_id not in task_lookup]

    teams = []
    for prefix in active_prefixes:
        for index in range(1, candidate_count + 1):
            teams.append(inspect_team(submissions_dir=submissions_dir, team=candidate_team_name(prefix, index), tasks=tasks))

    ready_team_count = sum(1 for team in teams if team["ready"])
    return {
        "status": "ready" if teams and ready_team_count == len(teams) and not missing_manifest_tasks else "not_ready",
        "p0_task_ids": active_task_ids,
        "manifest_task_count": len(tasks),
        "missing_manifest_tasks": missing_manifest_tasks,
        "team_prefixes": active_prefixes,
        "candidate_count": candidate_count,
        "team_count": len(teams),
        "ready_team_count": ready_team_count,
        "ready": bool(teams) and ready_team_count == len(teams) and not missing_manifest_tasks,
        "teams": teams,
        "evidence_boundary": (
            "P0 readiness proves local submission/package completeness only. It is not real NPU correctness or performance evidence."
        ),
    }


def render_p0_readiness_report(payload: dict[str, Any]) -> str:
    lines = [
        "# P0 Candidate Group Readiness",
        "",
        f"- status: `{payload.get('status')}`",
        f"- ready: `{payload.get('ready')}`",
        f"- manifest_task_count: {payload.get('manifest_task_count', 0)}",
        f"- team_count: {payload.get('team_count', 0)}",
        f"- ready_team_count: {payload.get('ready_team_count', 0)}",
        f"- team_prefixes: `{payload.get('team_prefixes', [])}`",
        "",
        "> This report is an upload/readiness gate. It does not replace official Ascend NPU runner correctness or performance.",
        "",
        "## P0 Tasks",
        "",
    ]
    for task_id in payload.get("p0_task_ids", []):
        lines.append(f"- `{task_id}`")

    lines.extend(
        [
            "",
            "## Teams",
            "",
            "| team | ready | package | missing in package | failed files |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for team in payload.get("teams", []):
        failed_files = [
            item.get("relative_path")
            for item in team.get("file_checks", [])
            if not item.get("passed")
        ]
        lines.append(
            "| "
            f"`{team.get('team')}` | "
            f"{team.get('ready')} | "
            f"{team.get('package_exists')} | "
            f"`{team.get('package_missing', [])}` | "
            f"`{failed_files}` |"
        )
    lines.append("")
    return "\n".join(lines)
