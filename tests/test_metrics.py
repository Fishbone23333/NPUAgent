from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from validator.metrics import compare_numeric_sequences, fast_p, pass_at_n, speedup


class MetricsTest(unittest.TestCase):
    def test_pass_at_n(self) -> None:
        self.assertEqual(pass_at_n([False, False, True, False], 1), 0.0)
        self.assertEqual(pass_at_n([False, False, True, False], 4), 1.0)

    def test_speedup(self) -> None:
        self.assertEqual(speedup(2.0, 1.0), 2.0)
        self.assertIsNone(speedup(None, 1.0))
        self.assertIsNone(speedup(1.0, 0.0))

    def test_fast_p(self) -> None:
        results = [
            {"correct_i": True, "speedup_i": 1.3},
            {"correct_i": True, "speedup_i": 0.9},
            {"correct_i": False, "speedup_i": 2.0},
            {"correct_i": True, "speedup_i": 1.15},
        ]
        self.assertEqual(fast_p(results, 1.0), 0.5)
        self.assertEqual(fast_p(results, 1.2), 0.25)

    def test_compare_numeric_sequences(self) -> None:
        result = compare_numeric_sequences([1.0, 2.0], [1.0, 2.000001], atol=1e-4)
        self.assertTrue(result["correct_i"])


if __name__ == "__main__":
    unittest.main()

