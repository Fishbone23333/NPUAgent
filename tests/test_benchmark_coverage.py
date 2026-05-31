from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.manifest import load_manifest
from reporter.benchmark_coverage import build_benchmark_coverage_report, render_benchmark_coverage_markdown


def write_text(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class BenchmarkCoverageTest(unittest.TestCase):
    def test_full_candidate_group_coverage_is_ready(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        cases = [task["benchmark_id"] for task in manifest["tasks"]]
        with tempfile.TemporaryDirectory() as tmp:
            submissions = Path(tmp) / "submissions"
            packages = []
            for index in range(1, 5):
                team = f"rag_agent_cand{index}"
                team_dir = submissions / team
                for task in manifest["tasks"]:
                    write_text(team_dir / task["tier"] / f"{task['op_name']}.py", "class ModelNew: pass\n")
                write_text(team_dir / "meta.json", json.dumps({"team_name": team, "generated_cases": cases}))
                write_text(submissions / f"{team}.tar.gz", "pkg")
                packages.append({"team": team, "validation": {"status": "pass"}})

            payload = build_benchmark_coverage_report(
                manifest=manifest,
                candidate_group_metadata={"selected_cases": cases, "packages": packages},
                submissions_dir=submissions,
            )
            report = render_benchmark_coverage_markdown(payload)

        self.assertEqual(payload["status"], "complete")
        self.assertTrue(payload["coverage_ready"])
        self.assertEqual(payload["template_covered_count"], payload["manifest_task_count"])
        self.assertIn("Benchmark Generation Coverage", report)

    def test_missing_team_file_marks_partial(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        cases = [task["benchmark_id"] for task in manifest["tasks"]]
        with tempfile.TemporaryDirectory() as tmp:
            submissions = Path(tmp) / "submissions"
            team_dir = submissions / "rag_agent_cand1"
            write_text(team_dir / "meta.json", json.dumps({"team_name": "rag_agent_cand1", "generated_cases": cases[:1]}))
            payload = build_benchmark_coverage_report(
                manifest=manifest,
                candidate_group_metadata={"selected_cases": cases, "packages": []},
                submissions_dir=submissions,
            )

        self.assertEqual(payload["status"], "partial")
        self.assertFalse(payload["coverage_ready"])

    def test_repaired_group_metadata_uses_generated_cases_fallback(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        cases = [task["benchmark_id"] for task in manifest["tasks"]]
        with tempfile.TemporaryDirectory() as tmp:
            submissions = Path(tmp) / "submissions"
            packages = []
            teams = []
            for index in range(1, 5):
                team = f"rag_agent_repaired_group_cand{index}"
                team_dir = submissions / team
                for task in manifest["tasks"]:
                    write_text(team_dir / task["tier"] / f"{task['op_name']}.py", "class ModelNew: pass\n")
                write_text(team_dir / "meta.json", json.dumps({"team_name": team, "generated_cases": cases}))
                write_text(submissions / f"{team}.tar.gz", "pkg")
                packages.append({"team": team, "validation": {"status": "pass"}})
                teams.append({"team": team, "generated_cases": cases})

            payload = build_benchmark_coverage_report(
                manifest=manifest,
                candidate_group_metadata={"teams": teams, "packages": packages},
                submissions_dir=submissions,
                team_prefix="rag_agent_repaired_group",
            )

        self.assertEqual(payload["status"], "complete")
        self.assertTrue(payload["coverage_ready"])
        self.assertEqual(payload["candidate_group_selected_count"], len(cases))
        self.assertEqual(payload["candidate_group_selected_source"], "teams.generated_cases")


if __name__ == "__main__":
    unittest.main()
