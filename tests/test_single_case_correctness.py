from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_single_case_correctness import write_result


class SingleCaseCorrectnessTest(unittest.TestCase):
    def test_write_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_result(Path(tmp), "team_a", "t1_gelu", {"correct_i": True})
            self.assertTrue(path.exists())
            self.assertTrue(path.name.startswith("single_case_correctness_team_a_t1_gelu"))
            self.assertTrue(json.loads(path.read_text())["correct_i"])


if __name__ == "__main__":
    unittest.main()

