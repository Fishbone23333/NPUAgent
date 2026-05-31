# Candidate Judge And Profiler Report

## Summary

- status: `complete`
- team_prefix: `rag_agent`
- devices: `['cpu']`
- npu_verified: `False`
- competition_metric_allowed: `False`
- evidence_level: `local_fixture_or_dry_run`
- task_count: 2
- candidate_count: 8
- selected_correct_count: 2
- selected_fast_count: 2
- selected_correct_rate: 1.00
- selected_fast_rate: 1.00
- mean_selected_speedup_i: 1.1805
- total_selected_weighted_score: 123.61
- mean_selected_weighted_score: 61.81

> The judge explains candidate selection. Official claims require accepted real NPU runner evidence.

## Selected Candidates

| case | selected | team | class | speedup | weighted_score | next_action | reason |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `t1_gelu` | `rag_agent_cand1_t1_gelu` | `rag_agent_cand1` | `correct_fast_1_1` | 1.2500 | 62.50 | `keep_best_and_profile_variants` | 正确且 speedup_i=1.2500，优先作为当前最佳候选。 |
| `t1_softmax` | `rag_agent_cand2_t1_softmax` | `rag_agent_cand2` | `correct_fast_1_1` | 1.1111 | 61.11 | `keep_best_and_profile_variants` | 正确且 speedup_i=1.1111，优先作为当前最佳候选。 |

## Per-Task Ranking

### `t1_gelu`

| rank | candidate | team | correct | speedup | weighted_score | class |
| ---: | --- | --- | --- | ---: | ---: | --- |
| 1 | `rag_agent_cand1_t1_gelu` | `rag_agent_cand1` | `True` | 1.2500 | 62.50 | `correct_fast_1_1` |
| 2 | `rag_agent_cand2_t1_gelu` | `rag_agent_cand2` | `True` | 1.1765 | 61.77 | `correct_fast_1_1` |
| 3 | `rag_agent_cand3_t1_gelu` | `rag_agent_cand3` | `True` | 1.0526 | 60.53 | `correct_fast_1_0` |
| 4 | `rag_agent_cand4_t1_gelu` | `rag_agent_cand4` | `True` | 1.0000 | 60.00 | `correct_baseline_or_slower` |

### `t1_softmax`

| rank | candidate | team | correct | speedup | weighted_score | class |
| ---: | --- | --- | --- | ---: | ---: | --- |
| 1 | `rag_agent_cand2_t1_softmax` | `rag_agent_cand2` | `True` | 1.1111 | 61.11 | `correct_fast_1_1` |
| 2 | `rag_agent_cand1_t1_softmax` | `rag_agent_cand1` | `False` | 0.0000 | 0.00 | `wrong_result` |
| 3 | `rag_agent_cand3_t1_softmax` | `rag_agent_cand3` | `False` | 0.0000 | 0.00 | `wrong_result` |
| 4 | `rag_agent_cand4_t1_softmax` | `rag_agent_cand4` | `False` | 0.0000 | 0.00 | `wrong_result` |


> Candidate Judge ranks candidates from available summary metrics. If competition_metric_allowed=false, rankings are engineering guidance only and must not be reported as official NPU results.
