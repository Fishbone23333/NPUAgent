from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from retrieve_task_context import build_query


class RetrieveTaskContextTest(unittest.TestCase):
    def test_build_query_contains_task_fields(self) -> None:
        query = build_query(
            {
                "benchmark_id": "t1_gelu",
                "op_name": "gelu",
                "op_type": "activation",
                "dtype": "float32",
                "doc": "GELU activation",
            }
        )

        self.assertIn("t1_gelu", query)
        self.assertIn("activation", query)
        self.assertIn("correctness", query)


if __name__ == "__main__":
    unittest.main()

