from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from validator.scoring import compute_case_score, compute_score_breakdown, compute_weighted_score, enrich_candidate_score


class ScoringTest(unittest.TestCase):
    def test_official_speedup_score_curve(self) -> None:
        self.assertEqual(compute_case_score(None, correct=True), 0.0)
        self.assertEqual(compute_case_score(1.0, correct=False), 0.0)
        self.assertAlmostEqual(compute_case_score(0.5, correct=True), 30.0)
        self.assertAlmostEqual(compute_case_score(1.0, correct=True), 60.0)
        self.assertAlmostEqual(compute_case_score(3.0, correct=True), 80.0)
        self.assertAlmostEqual(compute_case_score(5.0, correct=True), 100.0)
        self.assertAlmostEqual(compute_case_score(9.0, correct=True), 100.0)

    def test_tier_weighted_score_uses_lite_benchmark_weights(self) -> None:
        self.assertAlmostEqual(compute_weighted_score("t1", 2.0, correct=True), 70.0)
        self.assertAlmostEqual(compute_weighted_score("t2", 2.0, correct=True), 105.0)
        self.assertAlmostEqual(compute_weighted_score("t3", 2.0, correct=True), 140.0)

    def test_breakdown_and_enrichment_use_official_fields(self) -> None:
        breakdown = compute_score_breakdown("t2", 1.5, correct=True)

        self.assertEqual(breakdown["tier_weight"], 1.5)
        self.assertAlmostEqual(float(breakdown["official_raw_score"]), 65.0)
        self.assertAlmostEqual(float(breakdown["official_weighted_score"]), 97.5)

        enriched = enrich_candidate_score({"tier": "t2", "correct_i": True, "speedup_i": 1.5, "weighted_score": 1.0})

        self.assertAlmostEqual(enriched["score"], 65.0)
        self.assertAlmostEqual(enriched["weighted_score"], 97.5)
        self.assertAlmostEqual(enriched["official_weighted_score"], 97.5)


if __name__ == "__main__":
    unittest.main()
