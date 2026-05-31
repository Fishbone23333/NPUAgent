# Runner Import Summary: rule_based_agent

- device: cpu
- candidates: 2
- Pass@1: 1.00
- Pass@4: 1.00
- fast_1.0: 0.50
- fast_1.1: 0.50
- fast_1.2: 0.50
- runner passed: 1
- runner failed: 1
- runner weighted score: 62.5

## Cases

| case | status | correct | speedup | max_abs | max_rel | score | error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `t1/gelu` | pass | True | 1.25 | 0.0 | 0.0 | 62.5 |  |
| `t1/softmax` | fail | False | None | 0.2 | 0.3 | 0.0 | numeric mismatch |
