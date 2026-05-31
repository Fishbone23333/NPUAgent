# LLM Backend Readiness

- status: `missing_env`
- backend: `openai-compatible`
- provider: `openai_compatible`
- model: ``
- config_complete: `False`
- smoke_test_requested: `False`
- smoke_passed: `False`
- code_extract_ok: `False`
- backend_verified_for_competition: `False`
- latency_ms: `None`
- error: `Missing required model API environment variables.`

## Environment

| name | required | present | display_value |
| --- | --- | --- | --- |
| `NPUAGENT_LLM_BASE_URL` | True | False | `<missing>` |
| `NPUAGENT_LLM_API_KEY` | True | False | `<missing>` |
| `NPUAGENT_LLM_MODEL` | True | False | `<missing>` |
| `NPUAGENT_LLM_TIMEOUT` | False | False | `<missing>` |
| `NPUAGENT_LLM_TEMPERATURE` | False | False | `<missing>` |

## Missing Required Env

- `NPUAGENT_LLM_BASE_URL`
- `NPUAGENT_LLM_API_KEY`
- `NPUAGENT_LLM_MODEL`

> LLM readiness is AI workflow evidence only. A real LLM candidate counts in the development audit only after an openai-compatible backend call succeeds and candidate llm_metadata.backend_verified=true.
