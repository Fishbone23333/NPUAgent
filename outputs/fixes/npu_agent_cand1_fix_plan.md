# Failure Analysis

- failed_count: 1
- error_type_counts: {'wrong_result': 1}

## Suggestions

### t1_gelu

- candidate_id: `agent_cand1_t1_gelu`
- error_type: `wrong_result`
- severity: `high`
- summary: Candidate ran but did not match the reference output.

Likely causes:
- Shape, axis, broadcast, or keepdims semantics do not match the reference.
- Numerical formula differs from the reference implementation.
- GELU approximation mode may differ from torch.nn.functional.gelu.

Actions:
- Compare output shape against the reference before checking values.
- Check dtype conversion and accumulation dtype.
- Create a small deterministic input for manual verification.
- Use torch.nn.functional.gelu without changing approximate mode before optimizing.

Regression tests:
- Add one tiny deterministic tensor case.
- Add one real Benchmark shape case.
- Track max_abs_error and max_rel_error after repair.

Prompt hint: Repair t1_gelu by preserving reference semantics for gelu; do not optimize until correctness passes.
