from __future__ import annotations

import json
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from runtime.cloud_evidence_bundle import load_json_if_exists, sha256_file


REPORT_ALLOWLIST = {
    "outputs/reports/npu_cloud_result_verification.json",
    "outputs/reports/npu_cloud_result_verification.md",
    "outputs/reports/npu_cloud_return_processing.json",
    "outputs/reports/npu_cloud_return_processing.md",
    "outputs/reports/npu_cloud_return_processing_repaired.json",
    "outputs/reports/npu_cloud_return_processing_repaired.md",
    "outputs/reports/project_status_report.json",
    "outputs/reports/project_status_report.md",
    "outputs/reports/development_plan_audit.json",
    "outputs/reports/development_plan_audit.md",
    "outputs/reports/rag_agent_candidate_group_summary.md",
}

PREFIX_ALLOWLIST = (
    "outputs/npu_runner_results/",
    "outputs/metrics/",
    "outputs/fixes/",
    "data/failure_cases/",
    "data/failure_cases_repaired/",
    "docs/failure_cases/",
    "docs/failure_cases_repaired/",
)

SUBMISSION_ALLOWLIST_PREFIXES = (
    "outputs/submissions/rag_agent_repaired",
)


@dataclass(frozen=True)
class PromotionFile:
    path: str
    category: str
    size_bytes: int
    sha256: str
    source_path: str
    target_path: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_manifest_path(value: Any) -> str:
    path = str(value or "").replace("\\", "/").strip()
    if not path:
        raise ValueError("empty manifest path")
    candidate = Path(path)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"unsafe manifest path: {path}")
    return path


def is_allowed_promotion_path(relative_path: str) -> bool:
    path = relative_path.replace("\\", "/")
    if path in REPORT_ALLOWLIST:
        return True
    if any(path.startswith(prefix) for prefix in PREFIX_ALLOWLIST):
        return True
    return any(path.startswith(prefix) for prefix in SUBMISSION_ALLOWLIST_PREFIXES)


def is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def load_verified_import(import_report_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    import_report = load_json_if_exists(import_report_path)
    if import_report is None:
        raise FileNotFoundError(f"Missing import report: {import_report_path}")
    manifest_path = Path(str(import_report.get("manifest_path", "")))
    manifest = load_json_if_exists(manifest_path)
    if manifest is None:
        raise FileNotFoundError(f"Missing evidence manifest: {manifest_path}")
    return import_report, manifest


def collect_promotion_files(
    *,
    bundle_dir: Path,
    manifest: dict[str, Any],
    target_root: Path,
) -> tuple[list[PromotionFile], list[dict[str, Any]], list[dict[str, Any]]]:
    planned: list[PromotionFile] = []
    ignored: list[dict[str, Any]] = []
    unsafe: list[dict[str, Any]] = []
    resolved_bundle = bundle_dir.resolve()
    resolved_target_root = target_root.resolve()

    for item in manifest.get("files", []):
        raw_path = item.get("path")
        try:
            relative_path = normalize_manifest_path(raw_path)
        except ValueError as exc:
            unsafe.append({"path": str(raw_path), "reason": str(exc)})
            continue

        if not is_allowed_promotion_path(relative_path):
            ignored.append(
                {
                    "path": relative_path,
                    "category": item.get("category"),
                    "reason": "not_in_promotion_allowlist",
                }
            )
            continue

        source_path = (bundle_dir / relative_path).resolve()
        target_path = (target_root / relative_path).resolve()
        if not is_relative_to(source_path, resolved_bundle):
            unsafe.append({"path": relative_path, "reason": "source_outside_bundle"})
            continue
        if not is_relative_to(target_path, resolved_target_root):
            unsafe.append({"path": relative_path, "reason": "target_outside_workspace"})
            continue
        if not source_path.exists():
            unsafe.append({"path": relative_path, "reason": "source_missing"})
            continue
        if source_path.is_symlink():
            unsafe.append({"path": relative_path, "reason": "source_is_symlink"})
            continue

        planned.append(
            PromotionFile(
                path=relative_path,
                category=str(item.get("category") or "unknown"),
                size_bytes=int(item.get("size_bytes") or source_path.stat().st_size),
                sha256=str(item.get("sha256") or sha256_file(source_path)),
                source_path=str(source_path),
                target_path=str(target_path),
            )
        )

    planned.sort(key=lambda entry: entry.path)
    ignored.sort(key=lambda entry: entry["path"])
    unsafe.sort(key=lambda entry: entry["path"])
    return planned, ignored, unsafe


def classify_existing_targets(files: list[PromotionFile]) -> list[dict[str, Any]]:
    existing: list[dict[str, Any]] = []
    for item in files:
        target = Path(item.target_path)
        if not target.exists():
            continue
        actual_sha = sha256_file(target)
        existing.append(
            {
                "path": item.path,
                "target_path": item.target_path,
                "same_sha256": actual_sha == item.sha256,
                "target_sha256": actual_sha,
                "source_sha256": item.sha256,
            }
        )
    return existing


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def render_promotion_report(payload: dict[str, Any]) -> str:
    lines = [
        "# NPU Cloud Evidence Promotion",
        "",
        f"- status: `{payload.get('status')}`",
        f"- dry_run: `{payload.get('dry_run')}`",
        f"- official_metric_allowed: `{payload.get('official_metric_allowed')}`",
        f"- evidence_level: `{payload.get('evidence_level')}`",
        f"- accepted_for_competition_metrics: `{payload.get('accepted_for_competition_metrics')}`",
        f"- allow_weak_evidence: `{payload.get('allow_weak_evidence')}`",
        f"- planned_file_count: {payload.get('planned_file_count', 0)}",
        f"- copied_file_count: {payload.get('copied_file_count', 0)}",
        f"- ignored_file_count: {payload.get('ignored_file_count', 0)}",
        f"- unsafe_file_count: {payload.get('unsafe_file_count', 0)}",
        f"- existing_conflict_count: {payload.get('existing_conflict_count', 0)}",
        f"- import_report_path: `{payload.get('import_report_path')}`",
        f"- source_archive_sha256: `{payload.get('source_archive_sha256')}`",
        "",
        "> Promotion is the only step that can move imported cloud evidence into formal project metric paths.",
        "",
        "## Planned Files",
        "",
    ]
    planned = payload.get("planned_files", [])
    if planned:
        for item in planned:
            lines.append(f"- `{item.get('path')}` -> `{item.get('target_path')}`")
    else:
        lines.append("- none")

    lines.extend(["", "## Existing Conflicts", ""])
    conflicts = payload.get("existing_conflicts", [])
    if conflicts:
        for item in conflicts:
            lines.append(f"- `{item.get('path')}`: target_sha256={item.get('target_sha256')}")
    else:
        lines.append("- none")

    lines.extend(["", "## Ignored Files", ""])
    ignored = payload.get("ignored_files", [])
    if ignored:
        for item in ignored[:50]:
            lines.append(f"- `{item.get('path')}`: {item.get('reason')}")
        if len(ignored) > 50:
            lines.append(f"- ... {len(ignored) - 50} more")
    else:
        lines.append("- none")

    lines.extend(["", "## Unsafe Files", ""])
    unsafe = payload.get("unsafe_files", [])
    if unsafe:
        for item in unsafe:
            lines.append(f"- `{item.get('path')}`: {item.get('reason')}")
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


def build_refusal_payload(
    *,
    status: str,
    reason: str,
    import_report_path: Path,
    import_report: dict[str, Any] | None,
    manifest: dict[str, Any] | None,
    dry_run: bool,
    allow_weak_evidence: bool,
) -> dict[str, Any]:
    manifest_summary = (import_report or {}).get("manifest_summary", {})
    accepted = bool(manifest_summary.get("accepted_for_competition_metrics"))
    return {
        "status": status,
        "reason": reason,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dry_run": dry_run,
        "allow_weak_evidence": allow_weak_evidence,
        "accepted_for_competition_metrics": accepted,
        "official_metric_allowed": False,
        "evidence_level": "L2_WEAK_DEMO" if allow_weak_evidence else "NOT_PROMOTED",
        "import_report_path": str(import_report_path),
        "bundle_dir": (import_report or {}).get("bundle_dir"),
        "source_archive_sha256": (import_report or {}).get("archive_sha256"),
        "manifest_status": (manifest or {}).get("status"),
        "planned_file_count": 0,
        "copied_file_count": 0,
        "ignored_file_count": 0,
        "unsafe_file_count": 0,
        "existing_conflict_count": 0,
        "planned_files": [],
        "copied_files": [],
        "ignored_files": [],
        "unsafe_files": [],
        "existing_conflicts": [],
    }


def write_promotion_outputs(
    payload: dict[str, Any],
    *,
    manifest_output: Path | None,
    report_output: Path | None,
) -> dict[str, Any]:
    if manifest_output is not None:
        write_json(manifest_output, payload)
        payload["promotion_manifest_path"] = str(manifest_output)
    if report_output is not None:
        write_text(report_output, render_promotion_report(payload))
        payload["promotion_report_path"] = str(report_output)
    if manifest_output is not None:
        write_json(manifest_output, payload)
    return payload


def promote_cloud_evidence(
    *,
    import_report_path: Path,
    target_root: Path,
    dry_run: bool = True,
    allow_weak_evidence: bool = False,
    overwrite: bool = False,
    manifest_output: Path | None = None,
    report_output: Path | None = None,
) -> dict[str, Any]:
    import_report, manifest = load_verified_import(import_report_path)
    file_verification = import_report.get("file_verification", {})
    if import_report.get("status") != "verified" or file_verification.get("passed") is not True:
        payload = build_refusal_payload(
            status="refused_unverified_import",
            reason="IMPORT_REPORT.json is not verified or file verification did not pass.",
            import_report_path=import_report_path,
            import_report=import_report,
            manifest=manifest,
            dry_run=dry_run,
            allow_weak_evidence=allow_weak_evidence,
        )
        return write_promotion_outputs(payload, manifest_output=manifest_output, report_output=report_output)

    manifest_summary = import_report.get("manifest_summary", {})
    accepted = bool(manifest_summary.get("accepted_for_competition_metrics"))
    if not accepted and not allow_weak_evidence:
        payload = build_refusal_payload(
            status="refused_weak_evidence",
            reason="accepted_for_competition_metrics is false; weak evidence cannot enter formal metric paths.",
            import_report_path=import_report_path,
            import_report=import_report,
            manifest=manifest,
            dry_run=dry_run,
            allow_weak_evidence=allow_weak_evidence,
        )
        return write_promotion_outputs(payload, manifest_output=manifest_output, report_output=report_output)

    bundle_dir = Path(str(import_report.get("bundle_dir", "")))
    target_root = target_root.resolve()
    planned, ignored, unsafe = collect_promotion_files(bundle_dir=bundle_dir, manifest=manifest, target_root=target_root)
    if unsafe:
        payload = build_refusal_payload(
            status="refused_unsafe_manifest_path",
            reason="Evidence manifest contains unsafe or missing paths.",
            import_report_path=import_report_path,
            import_report=import_report,
            manifest=manifest,
            dry_run=dry_run,
            allow_weak_evidence=allow_weak_evidence,
        )
        payload["unsafe_files"] = unsafe
        payload["unsafe_file_count"] = len(unsafe)
        payload["ignored_files"] = ignored
        payload["ignored_file_count"] = len(ignored)
        return write_promotion_outputs(payload, manifest_output=manifest_output, report_output=report_output)

    existing = classify_existing_targets(planned)
    conflicts = [item for item in existing if not item.get("same_sha256")]
    if conflicts and not dry_run and not overwrite:
        payload = build_refusal_payload(
            status="blocked_existing_files",
            reason="Target files already exist with different SHA256; rerun with overwrite to apply.",
            import_report_path=import_report_path,
            import_report=import_report,
            manifest=manifest,
            dry_run=dry_run,
            allow_weak_evidence=allow_weak_evidence,
        )
        payload["planned_files"] = [item.to_dict() for item in planned]
        payload["planned_file_count"] = len(planned)
        payload["ignored_files"] = ignored
        payload["ignored_file_count"] = len(ignored)
        payload["existing_conflicts"] = conflicts
        payload["existing_conflict_count"] = len(conflicts)
        return write_promotion_outputs(payload, manifest_output=manifest_output, report_output=report_output)

    copied: list[PromotionFile] = []
    if not dry_run:
        for item in planned:
            source = Path(item.source_path)
            target = Path(item.target_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and not overwrite and sha256_file(target) == item.sha256:
                copied.append(item)
                continue
            shutil.copy2(source, target)
            copied.append(item)

    official_metric_allowed = bool(accepted and not allow_weak_evidence)
    if dry_run:
        status = "dry_run_ready" if accepted else "dry_run_weak_evidence"
    else:
        status = "promoted" if accepted else "promoted_weak_evidence_demo"

    payload = {
        "status": status,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dry_run": dry_run,
        "allow_weak_evidence": allow_weak_evidence,
        "accepted_for_competition_metrics": accepted,
        "official_metric_allowed": official_metric_allowed,
        "evidence_level": "L4_FORMAL_METRIC" if official_metric_allowed else "L2_WEAK_DEMO",
        "import_report_path": str(import_report_path),
        "bundle_dir": str(bundle_dir),
        "target_root": str(target_root),
        "source_archive_sha256": import_report.get("archive_sha256"),
        "manifest_status": manifest.get("status"),
        "planned_file_count": len(planned),
        "copied_file_count": len(copied),
        "ignored_file_count": len(ignored),
        "unsafe_file_count": len(unsafe),
        "existing_conflict_count": len(conflicts),
        "planned_files": [item.to_dict() for item in planned],
        "copied_files": [item.to_dict() for item in copied],
        "ignored_files": ignored,
        "unsafe_files": unsafe,
        "existing_conflicts": conflicts,
        "npu_score_boundary": (
            "Only promoted evidence with official_metric_allowed=true should be cited as real competition metrics."
        ),
    }
    return write_promotion_outputs(payload, manifest_output=manifest_output, report_output=report_output)
