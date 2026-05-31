# Candidate Group Summary: rag_agent

- candidate_team_count: 4
- devices: `['cpu']`
- npu_verified: `False`
- task_count: 2
- candidate_count: 8
- missing_teams: `[]`
- task Pass@1: 0.50
- task Pass@4: 1.00
- task fast_1.0: 0.50
- task fast_1.1: 0.38
- task fast_1.2: 0.12
- overall candidate Pass@4: 1.00
- task-best official weighted score: 123.61 / 200.00
- task-best official score rate: 0.62

> Score fields use the official speedup/tier formula but are only competition evidence when sourced from accepted real Ascend NPU runner results.

## Tasks

| benchmark_id | tier | candidates | Pass@1 | Pass@4 | fast_1.0 | best_speedup_i | best_weighted_score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `t1_gelu` | `t1` | 4 | 1.00 | 1.00 | 0.75 | 1.2500 | 62.50 |
| `t1_softmax` | `t1` | 4 | 0.00 | 1.00 | 0.25 | 1.1111 | 61.11 |

## Tier Score Summary

| tier | tasks | Pass@4 tasks | score | max | score_rate | mean_best_speedup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `t1` | 2 | 2 | 123.61 | 200.00 | 0.62 | 1.1805 |
