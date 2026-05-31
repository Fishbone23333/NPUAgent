from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from agents.repair_generator import RepairGenerator
from benchmark.candidate_groups import candidate_team_name
from benchmark.manifest import load_manifest
from scripts.package_submission import package_submission


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate repaired candidate-group submissions from failure cases.")
    parser.add_argument("--failure-library", type=Path, default=ROOT / "data" / "failure_cases" / "index.json")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--base-team-prefix", default="rag_agent")
    parser.add_argument("--target-team-prefix", default="rag_agent_repaired_group")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument(
        "--metadata-output",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "rag_agent_repaired_group_candidates.json",
    )
    parser.add_argument("--package", action="store_true")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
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
    return parser.parse_args()


def load_failure_library(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def candidate_index_from_case(case: dict[str, Any]) -> int | None:
    value = case.get("candidate_index")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    team = str(case.get("candidate_team") or "")
    match = re.search(r"_cand(\d+)$", team)
    if match:
        return int(match.group(1))
    return None


def copy_team_dir(base_dir: Path, target_dir: Path, *, overwrite: bool) -> None:
    if target_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Target team exists; pass --overwrite to replace it: {target_dir}")
        shutil.rmtree(target_dir)
    if base_dir.exists():
        shutil.copytree(base_dir, target_dir)
    else:
        target_dir.mkdir(parents=True)


def relative_or_absolute(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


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


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def count_case_files(team_dir: Path) -> int:
    if not team_dir.exists():
        return 0
    return len([path for path in team_dir.rglob("*.py") if path.name != "__init__.py"])


def generate_repaired_candidate_group(
    *,
    failure_library: dict[str, Any],
    manifest: dict[str, Any],
    base_team_prefix: str,
    target_team_prefix: str,
    candidate_count: int,
    submissions_dir: Path,
    overwrite: bool,
) -> dict[str, Any]:
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    cases_by_index: dict[int, list[dict[str, Any]]] = {}
    for case in failure_library.get("cases", []):
        index = candidate_index_from_case(case)
        if index is None:
            continue
        cases_by_index.setdefault(index, []).append(case)

    generator = RepairGenerator()
    teams: list[dict[str, Any]] = []
    for index in range(1, candidate_count + 1):
        base_team = candidate_team_name(base_team_prefix, index)
        target_team = candidate_team_name(target_team_prefix, index)
        base_dir = submissions_dir / base_team
        target_dir = submissions_dir / target_team
        copy_team_dir(base_dir, target_dir, overwrite=overwrite)
        base_meta = load_json_if_exists(base_dir / "meta.json") or {}
        generated_cases = list(base_meta.get("generated_cases", []))

        repairs = []
        written_files = []
        skipped_cases = []
        for case in cases_by_index.get(index, []):
            benchmark_id = case.get("benchmark_id")
            task = task_by_id.get(str(benchmark_id))
            suggestion = dict(case.get("fix_suggestion") or {})
            suggestion.setdefault("benchmark_id", benchmark_id)
            suggestion.setdefault("candidate_id", case.get("candidate_id") or case.get("case_id"))
            repair = generator.generate(suggestion)
            repairs.append(repair.to_dict())
            if task is None or not repair.code:
                skipped_cases.append(case.get("case_id"))
                continue
            target_path = target_dir / task["tier"] / f"{task['op_name']}.py"
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(repair.code, encoding="utf-8")
            written_files.append(relative_or_absolute(target_path))

        meta = {
            "team_name": target_team,
            "group_name": target_team_prefix,
            "candidate_index": index,
            "base_team": base_team,
            "description": "Candidate-group repair generated from failure-case library.",
            "failure_case_count": len(cases_by_index.get(index, [])),
            "repair_files": written_files,
            "generated_cases": generated_cases,
            "inherited_case_count": len(generated_cases),
            "case_file_count": count_case_files(target_dir),
        }
        (target_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        teams.append(
            {
                "candidate_index": index,
                "base_team": base_team,
                "team": target_team,
                "failure_case_count": len(cases_by_index.get(index, [])),
                "generated_cases": generated_cases,
                "case_file_count": count_case_files(target_dir),
                "written_files": written_files,
                "skipped_cases": skipped_cases,
                "repairs": repairs,
            }
        )

    return {
        "base_team_prefix": base_team_prefix,
        "target_team_prefix": target_team_prefix,
        "candidate_count": candidate_count,
        "source_failure_cases": failure_library.get("case_count", len(failure_library.get("cases", []))),
        "teams": teams,
    }


def main() -> int:
    args = parse_args()
    library = load_failure_library(args.failure_library)
    manifest = load_manifest(args.manifest)
    payload = generate_repaired_candidate_group(
        failure_library=library,
        manifest=manifest,
        base_team_prefix=args.base_team_prefix,
        target_team_prefix=args.target_team_prefix,
        candidate_count=args.candidate_count,
        submissions_dir=args.submissions_dir,
        overwrite=args.overwrite,
    )

    package_records = []
    if args.package or args.validate:
        for team in payload["teams"]:
            package_path = args.submissions_dir / f"{team['team']}.tar.gz"
            package_submission(args.submissions_dir / team["team"], package_path)
            record = {"team": team["team"], "package": relative_or_absolute(package_path)}
            if args.validate:
                record["validation"] = validate_package(package_path, args.validate_script, args.bench_dir)
            package_records.append(record)
    payload["packages"] = package_records

    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote repaired candidate group metadata: {args.metadata_output}")
    print(f"teams={len(payload['teams'])} packages={len(package_records)}")
    failed_validations = [
        item for item in package_records if item.get("validation", {}).get("status") not in {None, "pass", "skipped_missing_validator"}
    ]
    return 1 if failed_validations else 0


if __name__ == "__main__":
    raise SystemExit(main())
