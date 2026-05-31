# Email Draft

Subject: 【资源申请】MindSpore赛道 NPU算子自动生成项目昇腾NPU云资源与模型API申请

尊敬的赛事组老师：

您好！我们拟参加 CCF 开源创新大赛 MindSpore 赛道“基于 AI/Agent 的 NPU 算子自动生成”赛题，项目名称为“基于 RAG 与多 Agent 的昇腾 NPU 算子自动生成系统”。

为完成赛题要求中的真实正确性验证、性能验证和 Pass@4 指标统计，现申请昇腾 NPU 云资源及模型 API 资源。

## 申请信息

- 团队名称：待补充
- 联系人：待补充
- 联系邮箱：待补充
- 学校/单位：待补充
- 项目仓库：待补充

## 已完成准备

- 项目书技术内容状态：technical_ready，待补个人/团队信息数量：8
- P0候选组上云前就绪：True，队伍就绪数：8/8
- P0任务：t1_fused_silu_and_mul, t1_gelu, t1_matmul_basic, t1_matmul_biasadd, t1_sigmoid_scale_sum, t1_softmax
- 云端交接包：D:\pyproject\NPUAgent\outputs\cloud_handoff\npu_cloud_handoff.tar.gz
- 交接包 SHA256：59018ae2f82b4c18279b9975f90a3b54c70892cbf427b68a938f3deadb884650
- 交接包上传前自检：valid，checked_file_count=491
- AI资产引用数：1446，覆盖率：0.875
- Agent Trace/RAG过程证据：complete，cases=13，records=52，retrieved_assets=440，repairs=3
- AI贡献/消融准备：ready_for_cloud_ablation，local_ready=True，competition_metric_allowed=False
- 候选Judge/Profiler排序：complete，evidence_level=local_fixture_or_dry_run，selected_correct_rate=1.0，selected_fast_rate=1.0，task_best_weighted_score=123.61099999999999
- 模型API readiness：missing_env，config_complete=False，verified=False
- Benchmark静态生成覆盖：13/13，coverage_ready=True
- Benchmark修复组静态生成覆盖：13/13，coverage_ready=True，source=teams.generated_cases

## 资源用途

- NPU资源：昇腾 NPU 云主机，需可运行 CANN、MindSpore/AKG、torch_npu 和官方 Benchmark runner
- 模型API：OpenAI-compatible 模型 API，用于真实 LLM 候选生成、Prompt 消融和修复策略生成
- 预计周期：初始 2 周，覆盖 P0 首跑、失败修复复测和复赛前性能实验

## 计划运行命令

- `python scripts/run_npu_cloud_official_flow.py --plan-only`
- `python scripts/run_npu_cloud_official_flow.py --execute`
- `python scripts/check_npu_environment.py --require-npu`
- `python scripts/audit_p0_readiness.py`
- `python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu --dry-run-smoke`
- `python scripts/check_llm_backend.py --smoke-test`
- `python scripts/build_llm_codegen_task_package.py`
- `python scripts/generate_llm_candidate_metadata.py --backend openai-compatible --case t1_gelu --candidate-count 1`
- `python scripts/generate_llm_repair_metadata.py --backend openai-compatible`
- `python scripts/import_llm_codegen_responses.py --responses outputs/llm_codegen_tasks/llm_codegen_responses.jsonl`

我们会严格区分本地 dry-run/CPU fixture 与真实 NPU runner 结果，只有真实昇腾 NPU 上产生的官方 runner JSON 会用于比赛正确性和性能指标。

烦请协助开通资源。谢谢！

待补充
