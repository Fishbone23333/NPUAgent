# P0 Candidate Group Readiness

- status: `ready`
- ready: `True`
- manifest_task_count: 6
- team_count: 8
- ready_team_count: 8
- team_prefixes: `['rag_agent', 'rag_agent_repaired_group']`

> This report is an upload/readiness gate. It does not replace official Ascend NPU runner correctness or performance.

## P0 Tasks

- `t1_fused_silu_and_mul`
- `t1_gelu`
- `t1_matmul_basic`
- `t1_matmul_biasadd`
- `t1_sigmoid_scale_sum`
- `t1_softmax`

## Teams

| team | ready | package | missing in package | failed files |
| --- | --- | --- | --- | --- |
| `rag_agent_cand1` | True | True | `[]` | `[]` |
| `rag_agent_cand2` | True | True | `[]` | `[]` |
| `rag_agent_cand3` | True | True | `[]` | `[]` |
| `rag_agent_cand4` | True | True | `[]` | `[]` |
| `rag_agent_repaired_group_cand1` | True | True | `[]` | `[]` |
| `rag_agent_repaired_group_cand2` | True | True | `[]` | `[]` |
| `rag_agent_repaired_group_cand3` | True | True | `[]` | `[]` |
| `rag_agent_repaired_group_cand4` | True | True | `[]` | `[]` |
