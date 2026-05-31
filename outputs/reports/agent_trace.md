# Agent Trace And RAG Evidence

- status: `complete`
- case_count: 13
- generation_record_count: 52
- retrieved_asset_count: 440
- strategy_counts: `{'correctness_first': 13, 'performance_oriented': 13, 'shape_specialized': 13, 'template_reuse': 13}`
- candidate_source_counts: `{'rule_based_strategy_template': 52}`
- failure_case_count: 3
- npu_verified_failure_case_count: 0
- repair_record_count: 3

> Agent trace is process evidence. It must be paired with real NPU runner results before claiming correctness/performance.

## Case Summary

| case | candidates | strategies | retrieved_assets | failures | repairs | top_assets |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| `t1_fused_silu_and_mul` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 36 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |
| `t1_gelu` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 32 | 0 | 0 | docs::benchmark_notes::t1_gelu.md, prompts::fixer::error_repair.md, prompts::coder::akg_candidate.md |
| `t1_matmul_basic` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 32 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |
| `t1_matmul_biasadd` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 36 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |
| `t1_sigmoid_scale_sum` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 40 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |
| `t1_softmax` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 44 | 3 | 3 | docs::failure_cases::t1_softmax__rag_agent_cand1__rag_agent_cand1_t1_softmax__wrong_result.md, docs::failure_cases::t1_softmax__rag_agent_cand3__rag_agent_cand3_t1_softmax__wrong_result.md, docs::failure_cases::t1_softmax__rag_agent_cand4__rag_agent_cand4_t1_softmax__wrong_result.md |
| `t2_add_rmsnorm_cast` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 36 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |
| `t2_add_rmsnorm_quant` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 36 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |
| `t2_moe_topk_softmax` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 40 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |
| `t2_rope` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 24 | 0 | 0 | prompts::fixer::error_repair.md, prompts::planner::base.md, prompts::coder::akg_candidate.md |
| `t3_causal_conv1d` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 24 | 0 | 0 | prompts::fixer::error_repair.md, prompts::planner::base.md, prompts::coder::akg_candidate.md |
| `t3_decode_mla` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 24 | 0 | 0 | prompts::fixer::error_repair.md, prompts::planner::base.md, prompts::coder::akg_candidate.md |
| `t3_layernorm_gated` | 4 | `correctness_first,performance_oriented,shape_specialized,template_reuse` | 36 | 0 | 0 | docs::benchmark_notes::manifest_summary.md, docs::benchmark_notes::t1_gelu.md, prompts::coder::akg_candidate.md |

## Example Traces

### `t1_fused_silu_and_mul`

- op: `fused_silu_and_mul` / `activation` / `float32`
- sample_team: `rag_agent_cand1`
- sample_candidate: `t1_fused_silu_and_mul_cand_1`
- strategy: `correctness_first`
- source: `rule_based_strategy_template`
- written_file: `outputs\submissions\rag_agent_cand1\t1\fused_silu_and_mul.py`
- retrieval_result_count: 9
- code_line_count: 13
- query_prefix: t1_fused_silu_and_mul fused_silu_and_mul activation float32 Generate a conservative correctness-first candidate. Compare against the reference implementation with tolerance. Measure only candidates that passed correctness checks. SwiGLU: si

### `t1_gelu`

- op: `gelu` / `activation` / `float32`
- sample_team: `rag_agent_cand1`
- sample_candidate: `t1_gelu_cand_1`
- strategy: `correctness_first`
- source: `rule_based_strategy_template`
- written_file: `outputs\submissions\rag_agent_cand1\t1\gelu.py`
- retrieval_result_count: 8
- code_line_count: 10
- query_prefix: t1_gelu gelu activation float32 Generate a conservative correctness-first candidate. Compare against the reference implementation with tolerance. Measure only candidates that passed correctness checks. GELU (Gaussian Error Linear Unit) acti

### `t1_matmul_basic`

- op: `matmul_basic` / `matmul` / `bfloat16`
- sample_team: `rag_agent_cand1`
- sample_candidate: `t1_matmul_basic_cand_1`
- strategy: `correctness_first`
- source: `rule_based_strategy_template`
- written_file: `outputs\submissions\rag_agent_cand1\t1\matmul_basic.py`
- retrieval_result_count: 8
- code_line_count: 10
- query_prefix: t1_matmul_basic matmul_basic matmul bfloat16 Generate a conservative correctness-first candidate. Compare against the reference implementation with tolerance. Measure only candidates that passed correctness checks. prompt skill correctness 

### `t1_matmul_biasadd`

- op: `matmul_biasadd` / `matmul` / `float16`
- sample_team: `rag_agent_cand1`
- sample_candidate: `t1_matmul_biasadd_cand_1`
- strategy: `correctness_first`
- source: `rule_based_strategy_template`
- written_file: `outputs\submissions\rag_agent_cand1\t1\matmul_biasadd.py`
- retrieval_result_count: 9
- code_line_count: 10
- query_prefix: t1_matmul_biasadd matmul_biasadd matmul float16 Generate a conservative correctness-first candidate. Compare against the reference implementation with tolerance. Measure only candidates that passed correctness checks. prompt skill correctne

### `t1_sigmoid_scale_sum`

- op: `sigmoid_scale_sum` / `activation` / `float32`
- sample_team: `rag_agent_cand1`
- sample_candidate: `t1_sigmoid_scale_sum_cand_1`
- strategy: `correctness_first`
- source: `rule_based_strategy_template`
- written_file: `outputs\submissions\rag_agent_cand1\t1\sigmoid_scale_sum.py`
- retrieval_result_count: 10
- code_line_count: 12
- query_prefix: t1_sigmoid_scale_sum sigmoid_scale_sum activation float32 Generate a conservative correctness-first candidate. Compare against the reference implementation with tolerance. Measure only candidates that passed correctness checks. prompt skill


> This report explains Agent/RAG/Fixer behavior from metadata. It is AI-process evidence, not real NPU correctness/performance evidence.
