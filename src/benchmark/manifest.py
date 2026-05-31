from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REQUIRED_MANIFEST_FIELDS = {"schema_version", "source", "status", "tasks"}
REQUIRED_TASK_FIELDS = {
    "benchmark_id",
    "op_name",
    "op_type",
    "problem_path",
    "reference_impl",
    "input_spec",
    "output_spec",
    "dtype",
    "shape",
    "baseline_cmd",
    "baseline_latency_ms",
    "tags",
}


class ManifestError(ValueError):
    """Raised when the Benchmark manifest is incomplete or malformed."""


def load_manifest(path: str | Path) -> dict[str, Any]:
    manifest_path = Path(path)
    with manifest_path.open("r", encoding="utf-8-sig") as handle:
        manifest = json.load(handle)
    validate_manifest(manifest)
    return manifest


def validate_manifest(manifest: dict[str, Any]) -> None:
    missing = REQUIRED_MANIFEST_FIELDS - manifest.keys()
    if missing:
        raise ManifestError(f"Manifest missing fields: {sorted(missing)}")

    tasks = manifest["tasks"]
    if not isinstance(tasks, list) or not tasks:
        raise ManifestError("Manifest must contain at least one task.")

    seen_ids: set[str] = set()
    for task in tasks:
        missing_task_fields = REQUIRED_TASK_FIELDS - task.keys()
        if missing_task_fields:
            raise ManifestError(
                f"Task missing fields: {task.get('benchmark_id', '<unknown>')} "
                f"{sorted(missing_task_fields)}"
            )
        benchmark_id = task["benchmark_id"]
        if benchmark_id in seen_ids:
            raise ManifestError(f"Duplicate benchmark_id: {benchmark_id}")
        seen_ids.add(benchmark_id)

        if not isinstance(task["input_spec"], list) or not task["input_spec"]:
            raise ManifestError(f"Task {benchmark_id} must define input_spec.")
        if not isinstance(task["tags"], list):
            raise ManifestError(f"Task {benchmark_id} tags must be a list.")


def summarize_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    counts_by_type: dict[str, int] = {}
    for task in manifest["tasks"]:
        counts_by_type[task["op_type"]] = counts_by_type.get(task["op_type"], 0) + 1
    return {
        "schema_version": manifest["schema_version"],
        "status": manifest["status"],
        "task_count": len(manifest["tasks"]),
        "counts_by_type": counts_by_type,
    }

