# Failure Case: t1_softmax__rag_agent_cand3__rag_agent_cand3_t1_softmax__wrong_result

## Metadata

- benchmark_id: `t1_softmax`
- candidate_id: `rag_agent_cand3_t1_softmax`
- candidate_team: `rag_agent_cand3`
- candidate_index: `3`
- op_type: `softmax`
- tier: `t1`
- dtype: `float32`
- npu_verified: `False`
- source_devices: `['cpu']`

## Failure

- error_type: `wrong_result`
- severity: `high`
- error: numeric mismatch
- max_abs_error: `0.2`
- max_rel_error: `0.3`

## Correctness Details

```json
{
  "max_abs_diff": 0.2,
  "max_rel_diff": 0.3,
  "atol": 0.01,
  "rtol": 0.01
}
```

## Likely Causes

- Shape, axis, broadcast, or keepdims semantics do not match the reference.
- Numerical formula differs from the reference implementation.
- Softmax dimension or numerical stabilization differs from the reference.

## Actions

- Compare output shape against the reference before checking values.
- Check dtype conversion and accumulation dtype.
- Create a small deterministic input for manual verification.
- Use the same dim argument as the reference Model.
- Use a numerically stable softmax formulation or torch.softmax first.

## Regression Tests

- Add one tiny deterministic tensor case.
- Add one real Benchmark shape case.
- Track max_abs_error and max_rel_error after repair.

## Prompt Hint

Repair t1_softmax by preserving reference semantics for softmax; do not optimize until correctness passes.
