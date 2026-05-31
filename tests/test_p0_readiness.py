from __future__ import annotations

import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.p0_readiness import build_p0_readiness, render_p0_readiness_report


def write_team(submissions_dir: Path, team: str, tasks: list[dict[str, object]], *, valid_code: bool = True) -> None:
    team_dir = submissions_dir / team
    team_dir.mkdir(parents=True)
    (team_dir / "meta.json").write_text(json.dumps({"team_name": team}), encoding="utf-8")
    for task in tasks:
        target = team_dir / str(task["tier"]) / f"{task['op_name']}.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        if valid_code:
            target.write_text(
                "class ModelNew:\n    def forward(self, x):\n        return x\n",
                encoding="utf-8",
            )
        else:
            target.write_text("class Wrong:\n    pass\n", encoding="utf-8")
    with tarfile.open(submissions_dir / f"{team}.tar.gz", "w:gz") as archive:
        for path in sorted(team_dir.rglob("*")):
            archive.add(path, arcname=(Path(team) / path.relative_to(team_dir)).as_posix())


class P0ReadinessTest(unittest.TestCase):
    def test_p0_readiness_passes_when_all_candidate_groups_are_complete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            submissions_dir = Path(tmp) / "submissions"
            tasks = [
                {
                    "benchmark_id": "t1_gelu",
                    "tier": "t1",
                    "op_name": "gelu",
                }
            ]
            manifest = {"tasks": tasks}
            for prefix in ["rag_agent", "rag_agent_repaired_group"]:
                for index in range(1, 3):
                    write_team(submissions_dir, f"{prefix}_cand{index}", tasks)

            payload = build_p0_readiness(
                manifest=manifest,
                submissions_dir=submissions_dir,
                team_prefixes=["rag_agent", "rag_agent_repaired_group"],
                candidate_count=2,
                p0_task_ids=["t1_gelu"],
            )
            report = render_p0_readiness_report(payload)

        self.assertTrue(payload["ready"])
        self.assertEqual(payload["ready_team_count"], 4)
        self.assertIn("P0 Candidate Group Readiness", report)

    def test_p0_readiness_fails_when_modelnew_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            submissions_dir = Path(tmp) / "submissions"
            tasks = [{"benchmark_id": "t1_gelu", "tier": "t1", "op_name": "gelu"}]
            write_team(submissions_dir, "rag_agent_cand1", tasks, valid_code=False)

            payload = build_p0_readiness(
                manifest={"tasks": tasks},
                submissions_dir=submissions_dir,
                team_prefixes=["rag_agent"],
                candidate_count=1,
                p0_task_ids=["t1_gelu"],
            )

        self.assertFalse(payload["ready"])
        self.assertFalse(payload["teams"][0]["file_checks"][0]["has_model_new"])


if __name__ == "__main__":
    unittest.main()
