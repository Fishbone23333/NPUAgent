# NPU Cloud Official Flow

- status: `planned`
- execute: `False`
- step_count: 13
- executed_step_count: 0
- failed_required_count: 0
- stopped_after: `None`
- stop_reason: `None`
- log_dir: `D:\pyproject\NPUAgent\outputs\cloud_flow_logs`

> Plan-only output is a reproducibility aid, not competition evidence.

## Steps

| # | name | required | status | returncode | command | logs |
| ---: | --- | --- | --- | ---: | --- | --- |
| 1 | `check_npu_environment` | True | `planned` | None | `python scripts/check_npu_environment.py --require-npu` |  |
| 2 | `audit_p0_readiness` | True | `planned` | None | `python scripts/audit_p0_readiness.py` |  |
| 3 | `base_group_smoke` | True | `planned` | None | `python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu --dry-run-smoke` |  |
| 4 | `check_real_llm_backend` | False | `planned` | None | `python scripts/check_llm_backend.py --smoke-test` |  |
| 5 | `generate_real_llm_metadata` | False | `planned` | None | `python scripts/generate_llm_candidate_metadata.py --backend openai-compatible --case t1_gelu --candidate-count 1` |  |
| 6 | `base_group_official` | True | `planned` | None | `python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu` |  |
| 7 | `process_base_cloud_return` | True | `planned` | None | `python scripts/process_npu_cloud_return.py --team-prefix rag_agent --min-task-count 6` |  |
| 8 | `generate_repairs` | True | `planned` | None | `python scripts/generate_candidate_group_repairs.py --failure-library data/failure_cases/index.json --base-team-prefix rag_agent --target-team-prefix rag_agent_repaired_group --package --validate --overwrite` |  |
| 9 | `repaired_group_smoke` | True | `planned` | None | `python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group --require-npu --dry-run-smoke` |  |
| 10 | `repaired_group_official` | True | `planned` | None | `python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group --require-npu` |  |
| 11 | `process_repaired_cloud_return` | True | `planned` | None | `python scripts/process_npu_cloud_return.py --team-prefix rag_agent_repaired_group --min-task-count 6 --failure-json-dir data/failure_cases_repaired --failure-docs-dir docs/failure_cases_repaired --failure-library-output data/failure_cases/repaired_index.json --failure-report-output docs/failure_cases/repaired_index.md --return-json-output outputs/reports/npu_cloud_return_processing_repaired.json --return-report-output outputs/reports/npu_cloud_return_processing_repaired.md` |  |
| 12 | `audit_development_plan` | True | `planned` | None | `python scripts/audit_development_plan.py` |  |
| 13 | `build_cloud_evidence_bundle` | False | `planned` | None | `python scripts/build_npu_cloud_evidence_bundle.py --overwrite` |  |

> This flow only produces competition evidence when executed on a real Ascend NPU and the verification report accepts the runner JSON. A plan-only or failed local run is not a score.
