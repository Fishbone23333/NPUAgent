# Runner Import Summary: rag_agent_cand3

- device: cpu
- candidates: 2
- Pass@1: 1.00
- Pass@4: 1.00
- fast_1.0: 0.50
- fast_1.1: 0.00
- fast_1.2: 0.00
- runner passed: 1
- runner failed: 1
- runner weighted score: 60.53

## Cases

| case | status | correct | speedup | score | error |
| --- | --- | --- | --- | --- | --- |
| `t1/gelu` | pass | True | 1.0526 | 60.53 |  |
| `t1/softmax` | fail | False | None | 0.0 | numeric mismatch |
