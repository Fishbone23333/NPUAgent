# Stage A Preflight Report

- overall: `通过`
- team_prefix: `rag_agent_repaired_group`
- candidate_count: `4`

## Commands

| name | status | returncode |
| --- | --- | --- |
| `unit_tests` | pass | `0` |
| `validate:rag_agent_repaired_group_cand1.tar.gz` | pass | `0` |
| `validate:rag_agent_repaired_group_cand2.tar.gz` | pass | `0` |
| `validate:rag_agent_repaired_group_cand3.tar.gz` | pass | `0` |
| `validate:rag_agent_repaired_group_cand4.tar.gz` | pass | `0` |
| `project_status_report` | pass | `0` |
| `ai_asset_usage_report` | pass | `0` |
| `llm_backend_readiness` | pass | `0` |
| `benchmark_generation_coverage` | pass | `0` |

## Gates

| name | status | detail |
| --- | --- | --- |
| `package_exists` | pass | D:\pyproject\NPUAgent\outputs\submissions\rag_agent_repaired_group_cand1.tar.gz |
| `package_exists` | pass | D:\pyproject\NPUAgent\outputs\submissions\rag_agent_repaired_group_cand2.tar.gz |
| `package_exists` | pass | D:\pyproject\NPUAgent\outputs\submissions\rag_agent_repaired_group_cand3.tar.gz |
| `package_exists` | pass | D:\pyproject\NPUAgent\outputs\submissions\rag_agent_repaired_group_cand4.tar.gz |
| `benchmark_manifest_ready` | pass | task_count=13 |
| `asset_index_ready` | pass | document_count=16 |
| `candidate_group_summary_available` | pass | team_prefix=rag_agent task_count=2 |
| `npu_verification_boundary_consistent` | pass | runner_device=cpu npu_verified=False candidate_group_devices=['cpu'] candidate_group_npu_verified=False |
| `unverified_report_warning_present` | pass | report must explicitly warn when no real NPU runner result is available |
| `ai_asset_usage_report_available` | pass | reference_count=1446 |
| `llm_backend_readiness_report_available` | pass | status=missing_env backend_verified_for_competition=False |
| `benchmark_generation_coverage_ready` | pass | manifest_task_count=13 template_covered_count=13 teams_ready=True |

## Next Step

如果本地预检通过，下一步是在昇腾 NPU 云资源上运行 `docs/npu_cloud_runbook.md` 中的候选组 smoke test 和正式 runner。
