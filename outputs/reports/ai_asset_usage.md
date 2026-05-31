# AI Asset Usage Report

## Summary

- metadata_sources: 3
- asset_references: 1446
- unique_assets: 14
- unique_benchmarks: 13
- unique_candidates: 52
- asset_index_coverage: 0.88

> This report proves which Prompt/Skill/doc assets were retrieved or attached in candidate metadata. It is usage evidence, not a substitute for real NPU correctness/performance.

## Counts

- by_type: `{'doc': 262, 'prompt': 684, 'skill': 500}`
- by_strategy: `{'correctness_first': 228, 'performance_oriented': 220, 'shape_specialized': 220, 'template_reuse': 220, 'unknown': 558}`
- by_benchmark: `{'t1_fused_silu_and_mul': 117, 't1_gelu': 120, 't1_matmul_basic': 104, 't1_matmul_biasadd': 117, 't1_sigmoid_scale_sum': 130, 't1_softmax': 143, 't2_add_rmsnorm_cast': 117, 't2_add_rmsnorm_quant': 117, 't2_moe_topk_softmax': 130, 't2_rope': 78, 't3_causal_conv1d': 78, 't3_decode_mla': 78, 't3_layernorm_gated': 117}`

## Top Assets

| asset | type | refs | benchmarks | candidates | avg_score |
| --- | --- | ---: | ---: | ---: | ---: |
| `prompts::coder::akg_candidate.md` | prompt | 171 | 13 | 52 | 0.0 |
| `prompts::fixer::error_repair.md` | prompt | 171 | 13 | 52 | 12.77 |
| `prompts::planner::base.md` | prompt | 171 | 13 | 52 | 9.35 |
| `prompts::reporter::report.md` | prompt | 171 | 13 | 52 | 0.0 |
| `skills::error_fix::SKILL.md` | skill | 171 | 13 | 52 | 0.0 |
| `skills::performance::SKILL.md` | skill | 171 | 13 | 52 | 0.0 |
| `docs::benchmark_notes::t1_gelu.md` | doc | 119 | 9 | 36 | 10.95 |
| `docs::benchmark_notes::manifest_summary.md` | doc | 104 | 8 | 32 | 14.0 |
| `skills::reduction_ops::SKILL.md` | skill | 78 | 6 | 24 | 0.0 |
| `skills::base_ops::SKILL.md` | skill | 67 | 5 | 20 | 0.0 |
| `docs::failure_cases::t1_softmax__rag_agent_cand1__rag_agent_cand1_t1_softmax__wrong_result.md` | doc | 13 | 1 | 4 | 54.0 |
| `docs::failure_cases::t1_softmax__rag_agent_cand3__rag_agent_cand3_t1_softmax__wrong_result.md` | doc | 13 | 1 | 4 | 54.0 |
| `docs::failure_cases::t1_softmax__rag_agent_cand4__rag_agent_cand4_t1_softmax__wrong_result.md` | doc | 13 | 1 | 4 | 54.0 |
| `skills::broadcast_ops::SKILL.md` | skill | 13 | 1 | 4 | 0.0 |

## Failure And Repair Evidence

- failure_case_count: 3
- npu_verified_failure_case_count: 0
- failure_error_type_counts: `{'wrong_result': 3}`
- prompt_hint_count: 3
- repair_team_count: 4
- repair_record_count: 3
- repair_source_counts: `{'rule_based_repair_template': 3}`
- repair_written_file_count: 3

## Unreferenced Indexed Assets

- `docs::benchmark_notes::README.md`
- `docs::failure_cases::index.md`
