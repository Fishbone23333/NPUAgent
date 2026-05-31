from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agents.llm_codegen_tasks import (  # noqa: E402
    build_llm_codegen_task_package,
    import_llm_codegen_responses,
    jsonl_records,
    render_llm_response_import_report,
    write_llm_codegen_task_package,
)


class LLMCodegenTasksTest(unittest.TestCase):
    def test_build_task_package_writes_auditable_jsonl_requests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / "task_package"
            payload = build_llm_codegen_task_package(
                root=ROOT,
                manifest_path=ROOT / "data" / "benchmark_manifest.json",
                cases=["t1_gelu"],
                candidate_count=2,
                retrieval_limit=3,
            )
            outputs = write_llm_codegen_task_package(payload, output_dir)
            records = jsonl_records(Path(outputs["requests"]))

        self.assertEqual(payload["status"], "complete")
        self.assertEqual(payload["request_count"], 2)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["benchmark_id"], "t1_gelu")
        self.assertIn("ModelNew", records[0]["request"]["system_prompt"])
        self.assertIn("Forward args", records[0]["request"]["user_prompt"])
        self.assertGreater(len(records[0]["retrieval"]["results"]), 0)

    def test_import_responses_counts_only_verified_non_fixture_llm_evidence(self) -> None:
        task_payload = build_llm_codegen_task_package(
            root=ROOT,
            manifest_path=ROOT / "data" / "benchmark_manifest.json",
            cases=["t1_gelu"],
            candidate_count=1,
            retrieval_limit=1,
        )
        request_id = task_payload["records"][0]["request_id"]
        responses = [
            {
                "request_id": request_id,
                "provider": "openai_compatible",
                "model": "code-model",
                "backend_verified": True,
                "latency_ms": 321.0,
                "text": """
```python
import torch

class ModelNew(torch.nn.Module):
    def forward(self, input_tensor):
        return input_tensor
```
""",
            },
            {
                "request_id": "missing",
                "provider": "fixture",
                "model": "fixture",
                "backend_verified": False,
                "text": "no usable code",
            },
        ]

        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp)
            payload = import_llm_codegen_responses(
                task_records=task_payload["records"],
                response_records=responses,
                team="llm_agent_imported",
                output_dir=output_dir,
            )
            report = render_llm_response_import_report(payload)

        self.assertEqual(payload["status"], "complete")
        self.assertEqual(payload["matched_response_count"], 1)
        self.assertEqual(payload["unknown_response_ids"], ["missing"])
        self.assertEqual(payload["verified_llm_candidate_count"], 1)
        self.assertEqual(payload["code_candidate_count"], 1)
        self.assertTrue(payload["written_files"])
        self.assertIn("Imported LLM Codegen Responses", report)
        metadata = payload["records"][0]["candidates"][0]["llm_metadata"]
        self.assertTrue(metadata["backend_verified"])
        self.assertEqual(metadata["provider"], "openai_compatible")


if __name__ == "__main__":
    unittest.main()
