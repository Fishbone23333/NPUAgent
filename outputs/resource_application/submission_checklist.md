# Resource/API Application Checklist

- status: `needs_personal_info`
- ready_to_send: `False`
- technical_ready: `True`
- manual_required: `True`
- manual_field_names: `['team_name', 'contact_name', 'contact_email', 'affiliation', 'gitlink_repo']`

## Checklist

| item | status | owner | detail |
| --- | --- | --- | --- |
| 项目书技术内容 | `pass` | Codex/参赛者 | status=technical_ready selected_path=D:\pyproject\NPUAgent\CCF开源创新大赛-MindSpore赛道项目书_初稿.docx |
| 项目书个人/团队信息 | `manual_required` | 参赛者 | placeholder_count=8 |
| P0候选组上云前就绪 | `pass` | Codex | ready_team_count=8 team_count=8 manifest_task_count=6 |
| NPU云端交接包 | `pass` | Codex | status=complete archive_path=D:\pyproject\NPUAgent\outputs\cloud_handoff\npu_cloud_handoff.tar.gz sha256=59018ae2f82b4c18279b9975f90a3b54c70892cbf427b68a938f3deadb884650 |
| NPU云端交接包上传前自检 | `pass` | Codex | status=valid checked_file_count=491 missing_required=0 forbidden_present=0 |
| 开发计划审计 | `pass` | Codex | counts_by_status={'complete': 30, 'external_required': 4, 'partial': 1} final_gate_open_count=4 |
| AI资产使用证据 | `pass` | Codex | reference_count=1446 coverage=0.875 |
| Agent Trace/RAG过程证据 | `pass` | Codex | status=complete case_count=13 record_count=52 retrieved_asset_count=440 repair_record_count=3 |
| AI贡献/消融准备报告 | `pass` | Codex | status=ready_for_cloud_ablation local_process_evidence_ready=True competition_metric_allowed=False |
| 候选Judge/Profiler排序报告 | `pass` | Codex | status=complete evidence_level=local_fixture_or_dry_run selected_correct_rate=1.0 selected_fast_rate=1.0 |
| 模型API readiness报告 | `pass` | Codex | status=missing_env backend=openai-compatible config_complete=False backend_verified_for_competition=False |
| Benchmark静态生成覆盖 | `pass` | Codex | status=complete manifest_task_count=13 template_covered_count=13 teams_ready=True |
| Benchmark修复组静态生成覆盖 | `pass` | Codex | status=complete manifest_task_count=13 selected_count=13 selected_source=teams.generated_cases teams_ready=True |
| 人工填写字段:team_name | `manual_required` | 参赛者 | 待补充 |
| 人工填写字段:contact_name | `manual_required` | 参赛者 | 待补充 |
| 人工填写字段:contact_email | `manual_required` | 参赛者 | 待补充 |
| 人工填写字段:affiliation | `manual_required` | 参赛者 | 待补充 |
| 人工填写字段:gitlink_repo | `manual_required` | 参赛者 | 待补充 |

## Attachments

| label | required | exists | path |
| --- | --- | --- | --- |
| 项目书初稿 | True | True | `D:\pyproject\NPUAgent\CCF开源创新大赛-MindSpore赛道项目书_初稿.docx` |
| NPU云端交接包 | True | True | `D:\pyproject\NPUAgent\outputs\cloud_handoff\npu_cloud_handoff.tar.gz` |
| 开发计划审计 | True | True | `D:\pyproject\NPUAgent\outputs\reports\development_plan_audit.md` |
| NPU云端交接包上传前自检 | True | True | `D:\pyproject\NPUAgent\outputs\reports\npu_cloud_handoff_validation.md` |
| P0 readiness报告 | True | True | `D:\pyproject\NPUAgent\outputs\reports\p0_readiness.md` |
| AI资产使用报告 | False | True | `D:\pyproject\NPUAgent\outputs\reports\ai_asset_usage.md` |
| Agent Trace/RAG过程证据报告 | False | True | `D:\pyproject\NPUAgent\outputs\reports\agent_trace.md` |
| AI贡献/消融准备报告 | False | True | `D:\pyproject\NPUAgent\outputs\reports\ai_contribution.md` |
| 候选Judge/Profiler排序报告 | False | True | `D:\pyproject\NPUAgent\outputs\reports\candidate_judge.md` |
| 模型API readiness报告 | False | True | `D:\pyproject\NPUAgent\outputs\reports\llm_backend_readiness.md` |
| Benchmark静态生成覆盖报告 | False | True | `D:\pyproject\NPUAgent\outputs\reports\benchmark_generation_coverage.md` |
| Benchmark修复组静态生成覆盖报告 | False | True | `D:\pyproject\NPUAgent\outputs\reports\benchmark_generation_coverage_repaired.md` |
| 云端官方流程计划 | False | True | `D:\pyproject\NPUAgent\outputs\reports\npu_cloud_official_flow.md` |
| 云端证据回传包 | False | True | `D:\pyproject\NPUAgent\outputs\cloud_return\npu_cloud_evidence_bundle.tar.gz` |

## Open Final Gates

- `B` 真实昇腾 NPU 官方 runner 已跑通: runner_device=cpu project_npu_verified=False candidate_group_npu_verified=False cloud_verification_status=weak_or_local_evidence
- `C` P0 任务具备真实 NPU correctness/Pass@4 证据: task_count=2 npu_verified=False
- `C` 真实 NPU 失败案例进入 failure case library: npu_verified_failure_cases=0
- `E` 真实 NPU 性能指标 speedup_i / fast_p 可用于复赛报告: task_fast_1_0=0.5 task_fast_1_1=0.375 npu_verified=False

> 申请包证明项目已具备上云验证准备；它不是比赛成绩。只有真实昇腾 NPU 官方 runner 输出才能作为正确性和性能证据。
