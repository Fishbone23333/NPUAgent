from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from agents.fixer import build_fix_plan
from agents.repair_generator import RepairGenerator
from benchmark.manifest import load_manifest
from benchmark.runner_results import import_runner_report
from scripts.package_submission import package_submission


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one repair iteration from runner metrics to packaged submission.")
    parser.add_argument("input_json", type=Path, help="Imported metrics JSON or raw official runner JSON.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--base-team", default="rag_agent")
    parser.add_argument("--team", default="rag_agent_repaired_iter")
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--metrics-output", type=Path, default=None)
    parser.add_argument("--fix-plan-output", type=Path, default=None)
    parser.add_argument("--repair-metadata-output", type=Path, default=None)
    parser.add_argument("--package-output", type=Path, default=None)
    parser.add_argument(
        "--validate-script",
        type=Path,
        default=ROOT
        / ".external"
        / "akg"
        / "akg_agents"
        / "benchmark"
        / "akg_kernels_bench_lite"
        / "tools"
        / "validate_submission.py",
    )
    parser.add_argument(
        "--bench-dir",
        type=Path,
        default=ROOT / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite",
    )
    parser.add_argument("--skip-validate", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def load_candidate_payload(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    if "candidate_results" in payload:
        return payload
    if "cases" in payload:
        return import_runner_report(path)
    raise ValueError("Input JSON must contain candidate_results or official runner cases.")


def copy_submission_tree(base_dir: Path, target_dir: Path, *, overwrite: bool) -> None:
    if target_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Target submission exists; pass --overwrite to replace it: {target_dir}")
        shutil.rmtree(target_dir)
    if base_dir.exists():
        shutil.copytree(base_dir, target_dir)
    else:
        target_dir.mkdir(parents=True)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def apply_repairs(
    *,
    plan: dict[str, Any],
    manifest: dict[str, Any],
    base_dir: Path,
    target_dir: Path,
    base_team: str,
    team: str,
    overwrite: bool,
) -> dict[str, Any]:
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    copy_submission_tree(base_dir, target_dir, overwrite=overwrite)

    generator = RepairGenerator()
    repairs = []
    written_files = []
    for suggestion in plan.get("suggestions", []):
        benchmark_id = suggestion["benchmark_id"]
        task = task_by_id.get(benchmark_id)
        repair = generator.generate(suggestion)
        repairs.append(repair.to_dict())
        if not task or not repair.code:
            continue
        target_path = target_dir / task["tier"] / f"{task['op_name']}.py"
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(repair.code, encoding="utf-8")
        try:
            written_files.append(str(target_path.relative_to(ROOT)))
        except ValueError:
            written_files.append(str(target_path))

    meta = {
        "team_name": team,
        "description": "One-click repair iteration generated from runner metrics and FixerAgent suggestions.",
        "base_team": base_team,
        "failed_count": plan.get("failed_count", 0),
    }
    write_json(target_dir / "meta.json", meta)
    return {
        "team": team,
        "base_team": base_team,
        "written_files": written_files,
        "repairs": repairs,
    }


def validate_package(package_path: Path, validate_script: Path, bench_dir: Path) -> dict[str, Any]:
    if not validate_script.exists():
        return {"status": "skipped_missing_validator", "validate_script": str(validate_script)}
    command = [sys.executable, str(validate_script), str(package_path), "--bench-dir", str(bench_dir)]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return {
        "status": "pass" if completed.returncode == 0 else "fail",
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "command": command,
    }


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    payload = load_candidate_payload(args.input_json)
    tasks_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    plan = build_fix_plan(payload["candidate_results"], tasks_by_id)

    stem = args.input_json.stem
    metrics_output = args.metrics_output or ROOT / "outputs" / "metrics" / f"{stem}_repair_iteration_metrics.json"
    fix_plan_output = args.fix_plan_output or ROOT / "outputs" / "fixes" / f"{stem}_repair_iteration_fix_plan.json"
    repair_metadata_output = (
        args.repair_metadata_output or ROOT / "outputs" / "candidates" / f"{args.team}_repair_iteration.json"
    )
    package_output = args.package_output or ROOT / "outputs" / "submissions" / f"{args.team}.tar.gz"

    base_dir = args.submissions_dir / args.base_team
    target_dir = args.submissions_dir / args.team
    repair_metadata = apply_repairs(
        plan=plan,
        manifest=manifest,
        base_dir=base_dir,
        target_dir=target_dir,
        base_team=args.base_team,
        team=args.team,
        overwrite=args.overwrite,
    )
    package_submission(target_dir, package_output)

    validation = {"status": "skipped_by_flag"}
    if not args.skip_validate:
        validation = validate_package(package_output, args.validate_script, args.bench_dir)

    final_payload = {
        "input_json": str(args.input_json),
        "team": args.team,
        "base_team": args.base_team,
        "candidate_count": len(payload["candidate_results"]),
        "fix_plan": plan,
        "repair_metadata": repair_metadata,
        "package_output": str(package_output),
        "validation": validation,
    }

    write_json(metrics_output, final_payload)
    write_json(fix_plan_output, plan)
    write_json(repair_metadata_output, repair_metadata)

    print(f"Wrote repair iteration metrics: {metrics_output}")
    print(f"Wrote fix plan: {fix_plan_output}")
    print(f"Wrote repair metadata: {repair_metadata_output}")
    print(f"Wrote package: {package_output}")
    print(f"failed_count={plan['failed_count']} validation={validation['status']}")
    return 0 if validation.get("status") in {"pass", "skipped_by_flag", "skipped_missing_validator"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
