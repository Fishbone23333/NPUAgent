from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.ai_contribution import build_ai_contribution_report, render_ai_contribution_markdown


class AiContributionReportTest(unittest.TestCase):
    def test_build_report_marks_local_process_ready_but_not_competition_metrics(self) -> None:
        payload = build_ai_contribution_report(
            agent_trace={
                "status": "complete",
                "case_count": 13,
                "record_count": 52,
                "retrieved_asset_count": 440,
                "repair_record_count": 3,
                "failure_case_count": 3,
                "npu_verified_failure_case_count": 0,
            },
            ai_asset_usage={
                "reference_count": 1446,
                "unique_asset_count": 14,
                "referenced_asset_index_rate": 0.875,
            },
            benchmark_coverage={
                "coverage_ready": True,
                "manifest_task_count": 13,
            },
            benchmark_coverage_repaired={
                "coverage_ready": True,
                "manifest_task_count": 13,
            },
            llm_backend_readiness={
                "status": "missing_env",
                "config_complete": False,
                "backend_verified_for_competition": False,
            },
            llm_repair_metadata={
                "backend": "fixture",
                "record_count": 1,
                "verified_llm_repair_count": 0,
            },
            npu_cloud_verification={
                "status": "weak_or_local_evidence",
                "accepted_for_competition_metrics": False,
            },
            candidate_group_summary={
                "team_prefix": "rag_agent",
                "devices": ["cpu"],
                "npu_verified": False,
                "task_count": 2,
                "candidate_count": 8,
                "task_pass_at_4": 1.0,
                "task_fast_1_0": 0.5,
            },
        )
        report = render_ai_contribution_markdown(payload)

        self.assertEqual(payload["status"], "ready_for_cloud_ablation")
        self.assertTrue(payload["local_process_evidence_ready"])
        self.assertFalse(payload["competition_metric_allowed"])
        self.assertTrue(payload["llm_repair_prompt_flow_ready"])
        self.assertFalse(payload["claim_readiness"]["can_claim_real_performance_improvement"])
        self.assertTrue(payload["claim_readiness"]["can_claim_fixer_to_coder_repair_flow"])
        self.assertEqual(payload["local_metric_summary"]["evidence_level"], "local_fixture_or_dry_run")
        self.assertIn("AI Contribution And Ablation Readiness", report)
        self.assertIn("template_only_generation", report)
        self.assertIn("rag_augmented_generation", report)
        self.assertIn("fixer_to_coder_repair_loop", report)
        self.assertIn("llm_repair_prompt_flow_ready", report)

    def test_missing_core_evidence_is_partial(self) -> None:
        payload = build_ai_contribution_report(
            agent_trace=None,
            ai_asset_usage=None,
            benchmark_coverage=None,
            benchmark_coverage_repaired=None,
        )

        self.assertEqual(payload["status"], "partial")
        self.assertFalse(payload["local_process_evidence_ready"])


if __name__ == "__main__":
    unittest.main()
