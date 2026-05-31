# NPU Cloud Return Processing

- status: `processed_but_not_competition_evidence`
- team_prefix: `rag_agent`
- runner_dir: `tests\fixtures\candidate_group_runner_reports`
- accepted_for_competition_metrics: `False`
- task_count: 2
- task Pass@4: 1.00
- task fast_1.0: 0.50
- failure_case_count: 3
- npu_verified_failure_count: 0

> This processing report does not make weak evidence valid. Use `accepted_for_competition_metrics=true` before citing competition scores.

## Artifacts

- `D:\pyproject\NPUAgent\outputs\metrics\rag_agent_candidate_group_summary.json`
- `D:\pyproject\NPUAgent\outputs\reports\rag_agent_candidate_group_summary.md`
- `D:\pyproject\NPUAgent\outputs\reports\npu_cloud_result_verification.json`
- `D:\pyproject\NPUAgent\outputs\reports\npu_cloud_result_verification.md`
- `D:\pyproject\NPUAgent\data\failure_cases\t1_softmax__rag_agent_cand1__rag_agent_cand1_t1_softmax__wrong_result.json`
- `D:\pyproject\NPUAgent\docs\failure_cases\t1_softmax__rag_agent_cand1__rag_agent_cand1_t1_softmax__wrong_result.md`
- `D:\pyproject\NPUAgent\data\failure_cases\t1_softmax__rag_agent_cand3__rag_agent_cand3_t1_softmax__wrong_result.json`
- `D:\pyproject\NPUAgent\docs\failure_cases\t1_softmax__rag_agent_cand3__rag_agent_cand3_t1_softmax__wrong_result.md`
- `D:\pyproject\NPUAgent\data\failure_cases\t1_softmax__rag_agent_cand4__rag_agent_cand4_t1_softmax__wrong_result.json`
- `D:\pyproject\NPUAgent\docs\failure_cases\t1_softmax__rag_agent_cand4__rag_agent_cand4_t1_softmax__wrong_result.md`
- `D:\pyproject\NPUAgent\data\failure_cases\index.json`
- `D:\pyproject\NPUAgent\docs\failure_cases\index.md`
- `D:\pyproject\NPUAgent\outputs\reports\project_status_report.json`
- `D:\pyproject\NPUAgent\outputs\reports\project_status_report.md`

## Open Verification Gates

- `environment_ready_for_official_runner`: ready_for_official_runner=False torch_npu_available=False device_count=None
- `candidate_runner_json_complete`: candidate_count=4 missing_teams=[] devices=['cpu']
- `candidate_group_summary_npu_verified`: npu_verified=False devices=['cpu']
