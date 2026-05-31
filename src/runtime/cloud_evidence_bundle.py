from __future__ import annotations

import hashlib
import json
import shutil
import tarfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


EXCLUDED_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


@dataclass(frozen=True)
class EvidenceSpec:
    relative_path: str
    category: str
    required: bool = False
    recursive: bool = True


@dataclass(frozen=True)
class EvidenceFile:
    path: str
    category: str
    size_bytes: int
    sha256: str
    source_path: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def default_evidence_specs() -> list[EvidenceSpec]:
    return [
        EvidenceSpec("outputs/npu_runner_results", "runner_json", required=False),
        EvidenceSpec("outputs/reports/npu_cloud_flow_diagnostics.json", "cloud_flow_diagnostic", required=False, recursive=False),
        EvidenceSpec("outputs/reports/npu_cloud_flow_diagnostics.md", "cloud_flow_diagnostic", required=False, recursive=False),
        EvidenceSpec("outputs/cloud_flow_logs", "cloud_flow_log", required=False),
        EvidenceSpec("outputs/reports", "report", required=True),
        EvidenceSpec("outputs/metrics", "metric", required=False),
        EvidenceSpec("outputs/fixes", "repair_evidence", required=False),
        EvidenceSpec("outputs/submissions", "submission_after_repair", required=False),
        EvidenceSpec("outputs/candidates", "candidate_metadata", required=False),
        EvidenceSpec("data/failure_cases", "failure_case", required=False),
        EvidenceSpec("data/failure_cases_repaired", "repaired_failure_case", required=False),
        EvidenceSpec("docs/failure_cases", "failure_case_doc", required=False),
        EvidenceSpec("docs/failure_cases_repaired", "repaired_failure_case_doc", required=False),
        EvidenceSpec("开发计划.md", "project_doc", required=False, recursive=False),
        EvidenceSpec("README.md", "project_doc", required=False, recursive=False),
        EvidenceSpec("docs/npu_cloud_runbook.md", "project_doc", required=False, recursive=False),
    ]


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def should_skip(relative_path: Path) -> bool:
    posix = relative_path.as_posix()
    return (
        any(part in EXCLUDED_PARTS for part in relative_path.parts)
        or relative_path.suffix in EXCLUDED_SUFFIXES
        or posix.startswith("outputs/cloud_handoff/")
        or posix.startswith("outputs/cloud_return/")
    )


def iter_spec_files(root: Path, spec: EvidenceSpec) -> Iterable[Path]:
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
            raise FileExistsError(f"Evidence bundle directory already exists: {target_dir}")
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)


def copy_evidence_files(
    *,
    source_root: Path,
    bundle_dir: Path,
    specs: list[EvidenceSpec],
) -> tuple[list[EvidenceFile], list[dict[str, Any]]]:
    copied: list[EvidenceFile] = []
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
                EvidenceFile(
                    path=relative_posix,
                    category=spec.category,
                    size_bytes=target.stat().st_size,
                    sha256=sha256_file(target),
                    source_path=str(source_file),
                )
            )

    copied.sort(key=lambda item: item.path)
    return copied, missing


def summarize_categories(files: list[EvidenceFile]) -> dict[str, dict[str, int]]:
    categories: dict[str, dict[str, int]] = {}
    for item in files:
        summary = categories.setdefault(item.category, {"file_count": 0, "size_bytes": 0})
        summary["file_count"] += 1
        summary["size_bytes"] += item.size_bytes
    return categories


def create_archive(bundle_dir: Path, archive_path: Path, *, overwrite: bool) -> None:
    if archive_path.exists():
        if not overwrite:
            raise FileExistsError(f"Evidence archive already exists: {archive_path}")
        archive_path.unlink()
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "w:gz") as archive:
        for path in sorted(bundle_dir.rglob("*")):
            if path.is_file():
                archive.add(path, arcname=(Path(bundle_dir.name) / path.relative_to(bundle_dir)).as_posix())


def collect_evidence_summary(root: Path) -> dict[str, Any]:
    verification = load_json_if_exists(root / "outputs" / "reports" / "npu_cloud_result_verification.json") or {}
    base_return = load_json_if_exists(root / "outputs" / "reports" / "npu_cloud_return_processing.json") or {}
    repaired_return = load_json_if_exists(root / "outputs" / "reports" / "npu_cloud_return_processing_repaired.json") or {}
    development_audit = load_json_if_exists(root / "outputs" / "reports" / "development_plan_audit.json") or {}
    cloud_flow = load_json_if_exists(root / "outputs" / "reports" / "npu_cloud_official_flow.json") or {}
    return {
        "accepted_for_competition_metrics": bool(verification.get("accepted_for_competition_metrics")),
        "verification_status": verification.get("status"),
        "base_return_status": base_return.get("status"),
        "repaired_return_status": repaired_return.get("status"),
        "cloud_flow_status": cloud_flow.get("status"),
        "cloud_flow_executed_step_count": cloud_flow.get("executed_step_count"),
        "development_final_gate_open_count": (development_audit.get("summary") or {}).get("final_gate_open_count"),
        "development_can_mark_goal_complete": (development_audit.get("summary") or {}).get("can_mark_goal_complete"),
    }


def render_evidence_bundle_report(payload: dict[str, Any]) -> str:
    evidence = payload.get("evidence_summary", {})
    lines = [
        "# NPU Cloud Evidence Bundle",
        "",
        f"- status: `{payload.get('status')}`",
        f"- bundle_name: `{payload.get('bundle_name')}`",
        f"- file_count: {payload.get('file_count', 0)}",
        f"- archive_path: `{payload.get('archive_path')}`",
        f"- archive_sha256: `{payload.get('archive_sha256')}`",
        f"- accepted_for_competition_metrics: `{evidence.get('accepted_for_competition_metrics')}`",
        f"- verification_status: `{evidence.get('verification_status')}`",
        f"- cloud_flow_status: `{evidence.get('cloud_flow_status')}`",
        f"- development_final_gate_open_count: {evidence.get('development_final_gate_open_count')}",
        "",
        "> This return bundle transports evidence. It does not make weak or local evidence valid.",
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

    lines.extend(["", "## Included Categories", "", "| category | files | bytes |", "| --- | ---: | ---: |"])
    for category, summary in sorted(payload.get("categories", {}).items()):
        lines.append(f"| `{category}` | {summary.get('file_count', 0)} | {summary.get('size_bytes', 0)} |")
    lines.append("")
    return "\n".join(lines)


def build_cloud_evidence_bundle(
    *,
    source_root: Path,
    output_dir: Path,
    bundle_name: str = "npu_cloud_evidence_bundle",
    specs: list[EvidenceSpec] | None = None,
    overwrite: bool = False,
    create_tarball: bool = True,
) -> dict[str, Any]:
    source_root = source_root.resolve()
    output_dir = output_dir.resolve()
    bundle_dir = output_dir / bundle_name
    archive_path = output_dir / f"{bundle_name}.tar.gz"

    prepare_bundle_dir(bundle_dir, output_dir, overwrite=overwrite)
    active_specs = specs if specs is not None else default_evidence_specs()
    files, missing = copy_evidence_files(source_root=source_root, bundle_dir=bundle_dir, specs=active_specs)
    required_missing = [item for item in missing if item.get("required")]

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
        "files": [item.to_dict() for item in files],
        "evidence_summary": collect_evidence_summary(source_root),
        "npu_score_boundary": (
            "Only accepted official runner outputs produced on a real Ascend NPU may be used as competition metrics. "
            "This bundle is a transport artifact."
        ),
    }

    manifest_path = bundle_dir / "EVIDENCE_MANIFEST.json"
    report_path = bundle_dir / "EVIDENCE_REPORT.md"
    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(render_evidence_bundle_report(payload), encoding="utf-8")

    if create_tarball:
        create_archive(bundle_dir, archive_path, overwrite=overwrite)
        payload["archive_sha256"] = sha256_file(archive_path)
        payload["archive_size_bytes"] = archive_path.stat().st_size
        manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        report_path.write_text(render_evidence_bundle_report(payload), encoding="utf-8")

    return payload


def safe_tar_members(archive_path: Path) -> list[tarfile.TarInfo]:
    with tarfile.open(archive_path, "r:gz") as archive:
        members = archive.getmembers()
    for member in members:
        name = member.name.replace("\\", "/")
        path = Path(name)
        if member.islnk() or member.issym():
            raise ValueError(f"Refusing link member in evidence archive: {member.name}")
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Refusing unsafe evidence archive path: {member.name}")
    return members


def extract_archive_safely(*, archive_path: Path, target_dir: Path, overwrite: bool) -> None:
    if target_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Import target already exists: {target_dir}")
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_tar_members(archive_path)
    with tarfile.open(archive_path, "r:gz") as archive:
        archive.extractall(target_dir, filter="data")


def find_imported_bundle_dir(import_dir: Path, expected_bundle_name: str) -> Path:
    direct = import_dir / expected_bundle_name
    if direct.exists():
        return direct
    candidates = [path for path in import_dir.iterdir() if path.is_dir() and (path / "EVIDENCE_MANIFEST.json").exists()]
    if len(candidates) == 1:
        return candidates[0]
    raise FileNotFoundError(f"Could not locate EVIDENCE_MANIFEST.json under {import_dir}")


def verify_imported_files(bundle_dir: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    checked = 0
    failures: list[dict[str, str]] = []
    for item in manifest.get("files", []):
        relative = Path(str(item.get("path", "")))
        path = bundle_dir / relative
        expected_sha = str(item.get("sha256", ""))
        if not path.exists():
            failures.append({"path": relative.as_posix(), "reason": "missing"})
            continue
        actual_sha = sha256_file(path)
        checked += 1
        if expected_sha and actual_sha != expected_sha:
            failures.append(
                {
                    "path": relative.as_posix(),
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


def render_evidence_import_report(payload: dict[str, Any]) -> str:
    verification = payload.get("file_verification", {})
    manifest_summary = payload.get("manifest_summary", {})
    lines = [
        "# NPU Cloud Evidence Import",
        "",
        f"- status: `{payload.get('status')}`",
        f"- archive_path: `{payload.get('archive_path')}`",
        f"- import_dir: `{payload.get('import_dir')}`",
        f"- bundle_dir: `{payload.get('bundle_dir')}`",
        f"- archive_sha256: `{payload.get('archive_sha256')}`",
        f"- manifest_status: `{manifest_summary.get('status')}`",
        f"- manifest_file_count: {manifest_summary.get('file_count')}",
        f"- accepted_for_competition_metrics: `{manifest_summary.get('accepted_for_competition_metrics')}`",
        f"- checked_file_count: {verification.get('checked_file_count', 0)}",
        f"- verification_passed: `{verification.get('passed')}`",
        "",
        "> Imported evidence is staged in an isolated directory. This script does not merge or overwrite project reports.",
        "",
        "## Verification Failures",
        "",
    ]
    failures = verification.get("failures", [])
    if failures:
        for failure in failures:
            lines.append(f"- `{failure.get('path')}`: {failure.get('reason')}")
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


def import_cloud_evidence_bundle(
    *,
    archive_path: Path,
    output_dir: Path,
    overwrite: bool = False,
    expected_bundle_name: str = "npu_cloud_evidence_bundle",
) -> dict[str, Any]:
    archive_path = archive_path.resolve()
    output_dir = output_dir.resolve()
    archive_stem = archive_path.name.replace(".tar.gz", "")
    import_dir = output_dir / archive_stem
    extract_archive_safely(archive_path=archive_path, target_dir=import_dir, overwrite=overwrite)
    bundle_dir = find_imported_bundle_dir(import_dir, expected_bundle_name)
    manifest_path = bundle_dir / "EVIDENCE_MANIFEST.json"
    manifest = load_json_if_exists(manifest_path)
    if manifest is None:
        raise FileNotFoundError(f"Missing evidence manifest after import: {manifest_path}")
    verification = verify_imported_files(bundle_dir, manifest)
    evidence_summary = manifest.get("evidence_summary", {})
    payload = {
        "status": "verified" if verification["passed"] else "verification_failed",
        "archive_path": str(archive_path),
        "archive_sha256": sha256_file(archive_path),
        "import_dir": str(import_dir),
        "bundle_dir": str(bundle_dir),
        "manifest_path": str(manifest_path),
        "manifest_summary": {
            "status": manifest.get("status"),
            "file_count": manifest.get("file_count"),
            "accepted_for_competition_metrics": evidence_summary.get("accepted_for_competition_metrics"),
            "verification_status": evidence_summary.get("verification_status"),
            "development_final_gate_open_count": evidence_summary.get("development_final_gate_open_count"),
        },
        "file_verification": verification,
        "npu_score_boundary": manifest.get("npu_score_boundary"),
    }
    report_path = import_dir / "IMPORT_REPORT.md"
    json_path = import_dir / "IMPORT_REPORT.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(render_evidence_import_report(payload), encoding="utf-8")
    payload["import_report"] = str(report_path)
    payload["import_json"] = str(json_path)
    return payload
