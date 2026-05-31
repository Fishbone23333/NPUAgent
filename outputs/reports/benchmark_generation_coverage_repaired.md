# Benchmark Generation Coverage

- status: `complete`
- team_prefix: `rag_agent_repaired_group`
- candidate_count: 4
- manifest_task_count: 13
- template_covered_count: 13
- template_coverage_rate: 1.00
- candidate_group_selected_count: 13
- candidate_group_selected_source: `teams.generated_cases`
- strategy_ready: `True`
- teams_ready: `True`
- coverage_ready: `True`

> Static coverage is necessary for cloud readiness, but it is not competition correctness/performance evidence.

## Missing Template Cases

- none

## Candidate Teams

| team | files | generated | validation | package | missing |
| --- | ---: | ---: | --- | --- | --- |
| `rag_agent_repaired_group_cand1` | 13 | 13 | `pass` | True | none |
| `rag_agent_repaired_group_cand2` | 13 | 13 | `pass` | True | none |
| `rag_agent_repaired_group_cand3` | 13 | 13 | `pass` | True | none |
| `rag_agent_repaired_group_cand4` | 13 | 13 | `pass` | True | none |

## Strategy Counts

| case | strategies |
| --- | ---: |
| `t1_fused_silu_and_mul` | 4 |
| `t1_gelu` | 4 |
| `t1_matmul_basic` | 4 |
| `t1_matmul_biasadd` | 4 |
| `t1_sigmoid_scale_sum` | 4 |
| `t1_softmax` | 4 |
| `t2_add_rmsnorm_cast` | 4 |
| `t2_add_rmsnorm_quant` | 4 |
| `t2_moe_topk_softmax` | 4 |
| `t2_rope` | 4 |
| `t3_causal_conv1d` | 4 |
| `t3_decode_mla` | 4 |
| `t3_layernorm_gated` | 4 |

> This coverage report proves static generation/package coverage only. It does not prove real NPU correctness or performance until official runner evidence is accepted.
