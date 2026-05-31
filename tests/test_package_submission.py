from __future__ import annotations

import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from package_submission import ensure_meta, package_submission


class PackageSubmissionTest(unittest.TestCase):
    def test_package_submission_contains_team_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            team_dir = root / "team_a"
            tier_dir = team_dir / "t1"
            tier_dir.mkdir(parents=True)
            (tier_dir / "gelu.py").write_text("class ModelNew:\n    pass\n", encoding="utf-8")
            ensure_meta(team_dir, "team_a")

            package_path = root / "team_a.tar.gz"
            package_submission(team_dir, package_path)

            self.assertTrue(package_path.exists())
            self.assertEqual(json.loads((team_dir / "meta.json").read_text())["team_name"], "team_a")
            with tarfile.open(package_path, "r:gz") as archive:
                names = archive.getnames()
            self.assertIn("team_a/meta.json", names)
            self.assertIn("team_a/t1/gelu.py", names)


if __name__ == "__main__":
    unittest.main()

