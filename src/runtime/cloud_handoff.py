from __future__ import annotations

import hashlib
import json
import shutil
import tarfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


EXCLUDED_PARTS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_RELATIVE_PATHS = {
    "data/project_profile.json",
}


@dataclass(frozen=True)
class HandoffSpec:
    relative_path: str
    category: str
    required: bool = True
    recursive: bool = True


@dataclass(frozen=True)
class HandoffFile:
    path: str
    category: str
    size_bytes: int
    sha256: str
    source_path: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


DEFAULT_TEAM_PREFIXES = ("rag_agent", "rag_agent_repaired_group")
DEFAULT_CANDIDATE_COUNT = 4
REQUIRED_ARCHIVE_MEMBERS = (
    "HANDOFF_MANIFEST.json",
    "CLOUD_COMMANDS.md",
    "README.md",
    "scripts/run_npu_cloud_official_flow.py",
    "scripts/check_npu_environment.py",
    "scripts/run_candidate_group_benchmark_iteration.py",
    ".external/akg/akg_agents/benchmark/akg_kernels_bench_lite/tools/run_bench.py",
    ".external/akg/akg_agents/benchmark/akg_kernels_bench_lite/tools/validate_submission.py",
    "outputs/submissions/rag_agent_cand1.tar.gz",
    "outputs/submissions/rag_agent_cand2.tar.gz",
    "outputs/submissions/rag_agent_cand3.tar.gz",
    "outputs/submissions/rag_agent_cand4.tar.gz",
    "outputs/submissions/rag_agent_repaired_group_cand1.tar.gz",
    "outputs/submissions/rag_agent_repaired_group_cand2.tar.gz",
    "outputs/submissions/rag_agent_repaired_group_cand3.tar.gz",
    "outputs/submissions/rag_agent_repaired_group_cand4.tar.gz",
)
FORBIDDEN_ARCHIVE_MEMBERS = (
    "data/project_profile.json",
)


def candidate_package_specs(
    *,
    team_prefixes: Iterable[str] = DEFAULT_TEAM_PREFIXES,
    candidate_count: int = DEFAULT_CANDIDATE_COUNT,
) -> list[HandoffSpec]:
    specs: list[HandoffSpec] = []
    for team_prefix in team_prefixes:
        for index in range(1, candidate_count + 1):
            specs.append(
                HandoffSpec(
                    f"outputs/submissions/{team_prefix}_cand{index}.tar.gz",
                    "submission_package",
                    required=True,
                    recursive=False,
                )
            )
    return specs


def default_handoff_specs() -> list[HandoffSpec]:
    return [
        HandoffSpec("README.md", "project_doc", required=True, recursive=False),
        HandoffSpec("开发计划.md", "project_doc", required=True, recursive=False),
        HandoffSpec("CCF开源创新大赛-MindSpore赛道项目书_初稿.docx", "project_doc", required=False, recursive=False),
        HandoffSpec("CCF开源创新大赛-MindSpore赛道项目书.docx", "project_doc", required=False, recursive=False),
        HandoffSpec("pyproject.toml", "project_config", required=True, recursive=False),
        HandoffSpec("src", "source_code", required=True),
        HandoffSpec("scripts", "source_code", required=True),
        HandoffSpec("tests", "test_code", required=True),
        HandoffSpec("data", "benchmark_data", required=True),
        HandoffSpec("docs", "project_doc", required=True),
        HandoffSpec("prompts", "ai_asset", required=True),
        HandoffSpec("skills", "ai_asset", required=True),
        HandoffSpec("outputs/submissions", "submission_workspace", required=True),
        HandoffSpec("outputs/reports", "evidence_report", required=False),
        HandoffSpec("outputs/metrics", "evidence_metrics", required=False),
        HandoffSpec("outputs/fixes", "repair_evidence", required=False),
        HandoffSpec("outputs/candidates", "candidate_metadata", required=False),
        HandoffSpec("outputs/llm_codegen_tasks", "llm_codegen_task_package", required=False),
        HandoffSpec("outputs/retrieval", "retrieval_evidence", required=False),
        HandoffSpec(
            ".external/akg/akg_agents/benchmark/akg_kernels_bench_lite",
            "official_benchmark_lite",
            required=True,
        ),
        *candidate_package_specs(),
    ]


def default_cloud_commands() -> list[dict[str, str]]:
    commands = [
        (
            "official_flow_plan",
            "python scripts/run_npu_cloud_official_flow.py --plan-only",
            "Write the full cloud command plan and report without executing NPU work.",
        ),
        (
            "official_flow_execute",
            "python scripts/run_npu_cloud_official_flow.py --execute",
            "Execute the full NPU cloud benchmark flow with per-step stdout/stderr logs. Use only on a real Ascend NPU cloud host.",
        ),
        (
            "check_npu_environment",
            "python scripts/check_npu_environment.py --require-npu",
            "Record CANN/MindSpore/torch_npu/AKG readiness before any official score run.",
        ),
        (
            "audit_p0_readiness",
            "python scripts/audit_p0_readiness.py",
            "Verify that all P0 candidate-group submission directories and tarballs are complete before running the cloud benchmark.",
        ),
        (
            "base_group_smoke",
            "python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu --dry-run-smoke",
            "Run a minimal official runner smoke test for the first four-candidate group.",
        ),
        (
            "check_real_llm_backend_optional",
            "python scripts/check_llm_backend.py --smoke-test",
            "Optional: verify the configured model API after setting NPUAGENT_LLM_BASE_URL/API_KEY/MODEL.",
        ),
        (
            "build_llm_codegen_task_package_optional",
            "python scripts/build_llm_codegen_task_package.py",
            "Optional: export auditable JSONL prompts for all lite Benchmark cases before model-backed generation.",
        ),
        (
            "generate_real_llm_metadata_optional",
            "python scripts/generate_llm_candidate_metadata.py --backend openai-compatible --case t1_gelu --candidate-count 1",
            "Optional: generate real LLM candidate metadata after setting NPUAGENT_LLM_BASE_URL/API_KEY/MODEL.",
        ),
        (
            "generate_llm_repair_metadata_optional",
            "python scripts/generate_llm_repair_metadata.py --backend openai-compatible",
            "Optional: feed Fixer suggestions back into CoderAgent through the configured model API.",
        ),
        (
            "import_llm_codegen_responses_optional",
            "python scripts/import_llm_codegen_responses.py --responses outputs/llm_codegen_tasks/llm_codegen_responses.jsonl",
            "Optional: import offline model responses into candidate metadata; responses file must be provided by the model workflow.",
        ),
        (
            "base_group_official",
            "python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu",
            "Run the full official runner iteration for task-level Pass@4 and fast_p.",
        ),
        (
            "process_base_cloud_return",
            "python scripts/process_npu_cloud_return.py --team-prefix rag_agent --min-task-count 6",
            "Process returned runner JSON into candidate-group summary, evidence verification, failure cases and project status.",
        ),
        (
            "export_real_failures",
            "python scripts/export_failure_cases.py outputs/metrics/rag_agent_candidate_group_summary.json",
            "Export real NPU failure cases for RAG/Fixer reuse.",
        ),
        (
            "generate_repairs",
            "python scripts/generate_candidate_group_repairs.py --failure-library data/failure_cases/index.json "
            "--base-team-prefix rag_agent --target-team-prefix rag_agent_repaired_group --package --validate --overwrite",
            "Regenerate repaired candidate groups from the failure library.",
        ),
        (
            "repaired_group_smoke",
            "python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group "
            "--require-npu --dry-run-smoke",
            "Smoke test repaired candidates before spending full benchmark time.",
        ),
        (
            "repaired_group_official",
            "python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group --require-npu",
            "Run the repaired group official iteration for before/after comparison.",
        ),
        (
            "process_repaired_cloud_return",
            "python scripts/process_npu_cloud_return.py --team-prefix rag_agent_repaired_group --min-task-count 6 "
            "--failure-json-dir data/failure_cases_repaired --failure-docs-dir docs/failure_cases_repaired "
            "--failure-library-output data/failure_cases/repaired_index.json "
            "--failure-report-output docs/failure_cases/repaired_index.md "
            "--return-json-output outputs/reports/npu_cloud_return_processing_repaired.json "
            "--return-report-output outputs/reports/npu_cloud_return_processing_repaired.md",
            "Process repaired runner JSON while preserving base-group real failure cases.",
        ),
        (
            "refresh_status",
            "python scripts/generate_project_status_report.py",
            "Refresh the project status report after importing real runner outputs.",
        ),
        (
            "audit_project_book",
            "python scripts/audit_project_book.py",
            "Audit project-book technical content and highlight personal/team placeholders before submission.",
        ),
        (
            "verify_base_group_results",
            "python scripts/verify_npu_cloud_results.py --team-prefix rag_agent --min-task-count 6",
            "Gate whether the returned base-group results are strong enough for competition metrics.",
        ),
        (
            "audit_plan",
            "python scripts/audit_development_plan.py",
            "Re-open the development audit and verify which final gates remain.",
        ),
        (
            "build_cloud_evidence_bundle",
            "python scripts/build_npu_cloud_evidence_bundle.py --overwrite",
            "Package cloud runner JSON, reports, logs, failure cases and repaired submissions for return to the local workspace.",
        ),
        (
            "diagnose_cloud_flow_if_failed",
            "python scripts/diagnose_cloud_flow.py",
            "If the official flow fails, summarize the first failing step, log tails, likely causes and returnable triage artifacts.",
        ),
    ]
    return [{"name": name, "command": command, "description": description} for name, command, description in commands]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def should_skip(relative_path: Path) -> bool:
    normalized = relative_path.as_posix()
    return (
        any(part in EXCLUDED_PARTS for part in relative_path.parts)
        or relative_path.suffix in EXCLUDED_SUFFIXES
        or normalized in EXCLUDED_RELATIVE_PATHS
        or normalized.startswith("outputs/reports/tmp_")
        or normalized.startswith("outputs/cloud_handoff/")
    )


def iter_spec_files(root: Path, spec: HandoffSpec) -> Iterable[Path]:
    source = root / spec.relative_path
    if not source.exists():
        return []
    if source.is_file():
        return [source]
    if not spec.recursive:
        return []
    return [path for path in sorted(source.rglob("*")) if path.is_file() and not should_skip(path.relative_to(root))]


def is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def prepare_bundle_dir(target_dir: Path, output_dir: Path, *, overwrite: bool) -> None:
    resolved_output = output_dir.resolve()
    resolved_target = target_dir.resolve()
    if not is_relative_to(resolved_target, resolved_output):
        raise ValueError(f"Refusing to prepare target outside output_dir: {target_dir}")
    if target_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Bundle directory already exists: {target_dir}")
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)


def copy_handoff_files(
    *,
    source_root: Path,
    bundle_dir: Path,
    specs: list[HandoffSpec],
) -> tuple[list[HandoffFile], list[dict[str, Any]]]:
    copied: list[HandoffFile] = []
    missing: list[dict[str, Any]] = []
    seen: set[str] = set()

    for spec in specs:
        source = source_root / spec.relative_path
        if not source.exists():
            missing.append({"path": spec.relative_path, "category": spec.category, "required": spec.required})
            continue

        for source_file in iter_spec_files(source_root, spec):
            relative = source_file.relative_to(source_root)
            relative_posix = relative.as_posix()
            if relative_posix in seen or should_skip(relative):
                continue
            seen.add(relative_posix)
            target = bundle_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_file, target)
            copied.append(
                HandoffFile(
                    path=relative_posix,
                    category=spec.category,
                    size_bytes=target.stat().st_size,
                    sha256=sha256_file(target),
                    source_path=str(source_file),
                )
            )

    copied.sort(key=lambda item: item.path)
    return copied, missing


def render_cloud_commands_markdown(commands: list[dict[str, str]], *, bundle_name: str) -> str:
    lines = [
        "# NPU Cloud Handoff Commands",
        "",
        "This file is the runnable command order for the Ascend NPU cloud machine.",
        "The commands generate evidence for the competition only when `--require-npu` passes and official runner JSON records an NPU/Ascend device.",
        "",
        "## Unpack",
        "",
        "```bash",
        f"tar -xzf {bundle_name}.tar.gz",
        f"cd {bundle_name}",
        "```",
        "",
        "## Command Order",
        "",
    ]
    for index, item in enumerate(commands, start=1):
        lines.extend(
            [
                f"### {index}. {item['name']}",
                "",
                item["description"],
                "",
                "```bash",
                item["command"],
                "```",
                "",
            ]
        )
    return "\n".join(lines)


def render_handoff_report(payload: dict[str, Any]) -> str:
    status = payload.get("status", "unknown")
    lines = [
        "# NPU Cloud Handoff Bundle",
        "",
        f"- status: `{status}`",
        f"- bundle_name: `{payload.get('bundle_name')}`",
        f"- file_count: {payload.get('file_count', 0)}",
        f"- total_size_bytes: {payload.get('total_size_bytes', 0)}",
        f"- archive_path: `{payload.get('archive_path') or ''}`",
        "",
        "> This bundle is a transport and reproducibility artifact. It is not correctness/performance evidence by itself.",
        "",
        "## Required Missing Files",
        "",
    ]
    required_missing = [item for item in payload.get("missing", []) if item.get("required")]
    if required_missing:
        for item in required_missing:
            lines.append(f"- `{item.get('path')}` ({item.get('category')})")
    else:
        lines.append("- none")

    lines.extend(
        [
            "",
            "## Cloud Command Summary",
            "",
        ]
    )
    for item in payload.get("commands", []):
        lines.append(f"- `{item.get('name')}`: `{item.get('command')}`")

    lines.extend(
        [
            "",
            "## Included Categories",
            "",
            "| category | files | bytes |",
            "| --- | ---: | ---: |",
        ]
    )
    for category, summary in sorted(payload.get("categories", {}).items()):
        lines.append(f"| `{category}` | {summary.get('file_count', 0)} | {summary.get('size_bytes', 0)} |")
    lines.append("")
    return "\n".join(lines)


def summarize_categories(files: list[HandoffFile]) -> dict[str, dict[str, int]]:
    categories: dict[str, dict[str, int]] = {}
    for item in files:
        current = categories.setdefault(item.category, {"file_count": 0, "size_bytes": 0})
        current["file_count"] += 1
        current["size_bytes"] += item.size_bytes
    return categories


def create_archive(bundle_dir: Path, archive_path: Path, *, overwrite: bool) -> Path:
    if archive_path.exists():
        if not overwrite:
            raise FileExistsError(f"Archive already exists: {archive_path}")
        archive_path.unlink()
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "w:gz") as archive:
        for path in sorted(bundle_dir.rglob("*")):
            if path.is_file():
                archive.add(path, arcname=(Path(bundle_dir.name) / path.relative_to(bundle_dir)).as_posix())
    return archive_path


def safe_tar_members(archive_path: Path) -> list[tarfile.TarInfo]:
    with tarfile.open(archive_path, "r:gz") as archive:
        members = archive.getmembers()
    for member in members:
        name = member.name.replace("\\", "/")
        path = Path(name)
        if member.islnk() or member.issym():
            raise ValueError(f"Refusing link member in handoff archive: {member.name}")
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Refusing unsafe handoff archive path: {member.name}")
    return members


def strip_bundle_prefix(member_name: str, bundle_name: str) -> str:
    normalized = member_name.replace("\\", "/")
    prefix = f"{bundle_name}/"
    return normalized[len(prefix) :] if normalized.startswith(prefix) else normalized


def read_manifest_from_archive(archive_path: Path, bundle_name: str) -> dict[str, Any]:
    manifest_member = f"{bundle_name}/HANDOFF_MANIFEST.json"
    with tarfile.open(archive_path, "r:gz") as archive:
        try:
            extracted = archive.extractfile(manifest_member)
        except KeyError as exc:
            raise FileNotFoundError(f"Missing handoff manifest in archive: {manifest_member}") from exc
        if extracted is None:
            raise FileNotFoundError(f"Could not read handoff manifest in archive: {manifest_member}")
        return json.loads(extracted.read().decode("utf-8-sig"))


def verify_archive_manifest_files(
    *,
    archive_path: Path,
    bundle_name: str,
    manifest: dict[str, Any],
) -> dict[str, Any]:
    failures: list[dict[str, str]] = []
    checked = 0
    with tarfile.open(archive_path, "r:gz") as archive:
        members = {strip_bundle_prefix(member.name, bundle_name): member for member in archive.getmembers() if member.isfile()}
        for item in manifest.get("files", []):
            relative = str(item.get("path", ""))
            member = members.get(relative)
            if member is None:
                failures.append({"path": relative, "reason": "missing_in_archive"})
                continue
            extracted = archive.extractfile(member)
            if extracted is None:
                failures.append({"path": relative, "reason": "unreadable_archive_member"})
                continue
            digest = hashlib.sha256()
            for chunk in iter(lambda: extracted.read(1024 * 1024), b""):
                digest.update(chunk)
            actual_sha = digest.hexdigest()
            checked += 1
            expected_sha = str(item.get("sha256", ""))
            if expected_sha and actual_sha != expected_sha:
                failures.append(
                    {
                        "path": relative,
                        "reason": "sha256_mismatch",
                        "expected": expected_sha,
                        "actual": actual_sha,
                    }
                )
    return {
        "checked_file_count": checked,
        "failure_count": len(failures),
        "failures": failures,
        "passed": not failures,
    }


def render_handoff_validation_report(payload: dict[str, Any]) -> str:
    verification = payload.get("file_verification", {})
    lines = [
        "# NPU Cloud Handoff Validation",
        "",
        f"- status: `{payload.get('status')}`",
        f"- archive_path: `{payload.get('archive_path')}`",
        f"- archive_sha256: `{payload.get('archive_sha256')}`",
        f"- manifest_status: `{payload.get('manifest_status')}`",
        f"- manifest_file_count: {payload.get('manifest_file_count')}",
        f"- checked_file_count: {verification.get('checked_file_count')}",
        f"- file_verification_passed: `{verification.get('passed')}`",
        f"- required_member_missing_count: {len(payload.get('missing_required_members', []))}",
        f"- forbidden_member_present_count: {len(payload.get('forbidden_members_present', []))}",
        "",
        "> This validation proves the upload bundle is internally consistent. It is not NPU correctness/performance evidence.",
        "",
        "## Missing Required Members",
        "",
    ]
    missing = payload.get("missing_required_members", [])
    if missing:
        for item in missing:
            lines.append(f"- `{item}`")
    else:
        lines.append("- none")

    lines.extend(["", "## Forbidden Members Present", ""])
    forbidden = payload.get("forbidden_members_present", [])
    if forbidden:
        for item in forbidden:
            lines.append(f"- `{item}`")
    else:
        lines.append("- none")

    lines.extend(["", "## File Verification Failures", ""])
    failures = verification.get("failures", [])
    if failures:
        for failure in failures:
            lines.append(f"- `{failure.get('path')}`: {failure.get('reason')}")
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


def validate_cloud_handoff(
    *,
    archive_path: Path,
    bundle_name: str = "npu_cloud_handoff",
    required_members: Iterable[str] = REQUIRED_ARCHIVE_MEMBERS,
    forbidden_members: Iterable[str] = FORBIDDEN_ARCHIVE_MEMBERS,
    json_output: Path | None = None,
    report_output: Path | None = None,
) -> dict[str, Any]:
    archive_path = archive_path.resolve()
    archive_sha256 = sha256_file(archive_path)
    members = safe_tar_members(archive_path)
    normalized_members = {strip_bundle_prefix(member.name, bundle_name) for member in members}
    manifest = read_manifest_from_archive(archive_path, bundle_name)
    file_verification = verify_archive_manifest_files(
        archive_path=archive_path,
        bundle_name=bundle_name,
        manifest=manifest,
    )
    missing_required = sorted(item for item in required_members if item not in normalized_members)
    forbidden_present = sorted(item for item in forbidden_members if item in normalized_members)
    manifest_archive_sha = manifest.get("archive_sha256")
    archive_sha_matches_manifest = not manifest_archive_sha or manifest_archive_sha == archive_sha256
    status = (
        "valid"
        if (
            manifest.get("status") == "complete"
            and file_verification.get("passed")
            and not missing_required
            and not forbidden_present
            and archive_sha_matches_manifest
        )
        else "invalid"
    )
    payload = {
        "status": status,
        "archive_path": str(archive_path),
        "archive_sha256": archive_sha256,
        "archive_size_bytes": archive_path.stat().st_size,
        "bundle_name": bundle_name,
        "member_count": len(members),
        "manifest_status": manifest.get("status"),
        "manifest_file_count": manifest.get("file_count"),
        "manifest_archive_sha256": manifest_archive_sha,
        "archive_sha256_matches_manifest": archive_sha_matches_manifest,
        "required_members": list(required_members),
        "missing_required_members": missing_required,
        "forbidden_members": list(forbidden_members),
        "forbidden_members_present": forbidden_present,
        "file_verification": file_verification,
        "npu_score_boundary": (
            "This validation checks handoff bundle integrity only. It does not prove real Ascend NPU correctness or performance."
        ),
    }
    if json_output:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if report_output:
        report_output.parent.mkdir(parents=True, exist_ok=True)
        report_output.write_text(render_handoff_validation_report(payload), encoding="utf-8")
    return payload


def build_cloud_handoff(
    *,
    source_root: Path,
    output_dir: Path,
    bundle_name: str = "npu_cloud_handoff",
    specs: list[HandoffSpec] | None = None,
    commands: list[dict[str, str]] | None = None,
    overwrite: bool = False,
    create_tarball: bool = True,
) -> dict[str, Any]:
    source_root = source_root.resolve()
    output_dir = output_dir.resolve()
    bundle_dir = output_dir / bundle_name
    archive_path = output_dir / f"{bundle_name}.tar.gz"

    prepare_bundle_dir(bundle_dir, output_dir, overwrite=overwrite)
    active_specs = specs if specs is not None else default_handoff_specs()
    files, missing = copy_handoff_files(source_root=source_root, bundle_dir=bundle_dir, specs=active_specs)

    active_commands = commands if commands is not None else default_cloud_commands()
    command_markdown = render_cloud_commands_markdown(active_commands, bundle_name=bundle_name)
    commands_path = bundle_dir / "CLOUD_COMMANDS.md"
    commands_path.write_text(command_markdown, encoding="utf-8")
    files.append(
        HandoffFile(
            path="CLOUD_COMMANDS.md",
            category="cloud_runbook",
            size_bytes=commands_path.stat().st_size,
            sha256=sha256_file(commands_path),
            source_path=str(commands_path),
        )
    )
    files.sort(key=lambda item: item.path)

    required_missing = [item for item in missing if item["required"]]
    payload: dict[str, Any] = {
        "bundle_name": bundle_name,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_root": str(source_root),
        "bundle_dir": str(bundle_dir),
        "archive_path": str(archive_path) if create_tarball else None,
        "status": "complete" if not required_missing else "missing_required_files",
        "file_count": len(files),
        "total_size_bytes": sum(item.size_bytes for item in files),
        "categories": summarize_categories(files),
        "missing": missing,
        "commands": active_commands,
        "files": [item.to_dict() for item in files],
        "npu_score_boundary": (
            "This handoff bundle is not a competition score. Only official runner outputs produced on a real Ascend NPU "
            "may be used as correctness/performance evidence."
        ),
    }

    manifest_path = bundle_dir / "HANDOFF_MANIFEST.json"
    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path = bundle_dir / "HANDOFF_REPORT.md"
    report_path.write_text(render_handoff_report(payload), encoding="utf-8")

    if create_tarball:
        create_archive(bundle_dir, archive_path, overwrite=overwrite)
        payload["archive_sha256"] = sha256_file(archive_path)
        payload["archive_size_bytes"] = archive_path.stat().st_size
        manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        report_path.write_text(render_handoff_report(payload), encoding="utf-8")

    return payload
