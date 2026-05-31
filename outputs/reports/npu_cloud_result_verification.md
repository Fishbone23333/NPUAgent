# NPU Cloud Result Verification

- status: `weak_or_local_evidence`
- accepted_for_competition_metrics: `False`
- team_prefix: `rag_agent`
- runner_dir: `tests\fixtures\candidate_group_runner_reports`
- min_task_count: 1

> This report is a gatekeeper: only accepted results should be used as real NPU correctness/performance evidence.

## Summary

- devices: `['cpu']`
- npu_verified: `False`
- task_count: 2
- candidate_count: 8
- task Pass@4: 1.00
- task fast_1.0: 0.50
- task fast_1.1: 0.38
- task fast_1.2: 0.12

## Checks

| check | status | detail |
| --- | --- | --- |
| `environment_ready_for_official_runner` | fail | ready_for_official_runner=False torch_npu_available=False device_count=None |
| `candidate_runner_json_complete` | fail | candidate_count=4 missing_teams=[] devices=['cpu'] |
| `candidate_group_summary_npu_verified` | fail | npu_verified=False devices=['cpu'] |
| `candidate_group_has_required_task_count` | pass | task_count=2 min_task_count=1 |
| `candidate_group_has_no_missing_teams` | pass | missing_teams=[] |
| `runner_correctness_metrics_complete` | pass | checked_case_count=8 missing_correctness_count=0 required_fields=['correct_i', 'max_abs_error', 'max_rel_error'] |
| `runner_performance_metrics_complete_for_correct` | pass | correct_case_count=5 missing_performance_count=0 required_fields=['latency_ms', 'baseline_latency_ms', 'speedup_i'] |

## Candidate Reports

| team | device | cases | schema | missing |
| --- | --- | ---: | --- | --- |
| `rag_agent_cand1` | `cpu` | 2 | True | False |
| `rag_agent_cand2` | `cpu` | 2 | True | False |
| `rag_agent_cand3` | `cpu` | 2 | True | False |
| `rag_agent_cand4` | `cpu` | 2 | True | False |

## Metric Quality

- checked_case_count: 8
- correct_case_count: 5
- correctness_metrics_complete: `True`
- performance_metrics_complete_for_correct: `True`
- missing_correctness_count: 0
- missing_performance_count: 0


## Open Final Gates

- `environment_ready_for_official_runner`: ready_for_official_runner=False torch_npu_available=False device_count=None
- `candidate_runner_json_complete`: candidate_count=4 missing_teams=[] devices=['cpu']
- `candidate_group_summary_npu_verified`: npu_verified=False devices=['cpu']
