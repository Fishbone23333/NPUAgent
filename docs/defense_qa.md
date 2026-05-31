# 答辩常见问题与回答

本文档用于复赛/决赛答辩准备。所有回答都必须遵守证据边界：本地静态校验、CPU fixture、dry-run、弱云端回传只能作为工程链路证据；真实正确率、`Pass@4`、性能和修复收益必须来自真实昇腾 NPU 官方 runner，并经过证据验收和受控晋升。

## 1. 项目一句话怎么介绍？

本项目是一个 AKG/AIKG-first 的昇腾 NPU 算子自动生成 Agent，面向官方 `akg_kernels_bench_lite` Benchmark，使用 RAG、多 Agent、候选组 `Pass@4`、官方 runner、失败修复和技能库沉淀，构建从问题描述到可验证算子候选的闭环。

## 2. 为什么选择 AKG/AIKG-first，而不是 TVM 或 Triton？

比赛推荐 AKG，官方 Benchmark、提交格式、AKG Agent 文档和 MindSpore 生态都与 AKG/AIKG 路线最直接对齐。TVM 更适合学习编译器抽象、调度搜索和跨后端设计；Triton/Triton-Ascend 更适合理解手写 kernel 与性能优化。但本项目的交付目标是比赛可复现和官方 runner 可验证，因此主线选择 AKG/AIKG-first，其他框架只作为参考和消融讨论。

## 3. AKG、TVM、Triton 都算编译器框架吗？

可以这样理解：AKG 和 TVM 更接近面向张量计算图/算子表达与调度优化的编译器框架；Triton 更偏面向高性能 kernel 的 DSL 与编译工具链。它们都涉及从高层表达生成后端可执行代码，但抽象层级、目标生态和使用方式不同。本项目不纠结名词分类，而是围绕官方 Benchmark 和昇腾 NPU runner 做可验证闭环。

## 4. 算子生成质量怎么证明？

先证明生成结果能进入官方 runner：候选提交包要符合 `ModelNew`、目录和打包规范。再在真实 NPU 上证明 correctness：输出类型、数量、shape 和数值误差必须满足官方阈值。最后只对正确候选计算 latency、speedup、`fast_p` 和 tier 加权分。本地目前能证明的是静态覆盖和打包链路，真实成绩仍等待上云 runner。

## 5. 为什么用 `Pass@4`？

代码生成不是每次都能一次命中正确实现。每个任务生成 4 个策略候选，可以用 `Pass@4` 衡量“给 Agent 多次机会后是否至少有一个正确候选”。为了对齐官方 runner，本项目不是在一个提交包里伪造 4 个候选，而是展开成 `rag_agent_cand1..4` 四个官方可评测队伍，再按 task 聚合。

## 6. 4 个候选有什么差异？

当前候选策略分为 `correctness_first`、`template_reuse`、`shape_specialized`、`performance_oriented`。它们分别偏向保守正确、复用模板、shape/dtype 专门化和性能方向探索。后续真实 LLM API 接入后，这些策略会从规则模板过渡到模型生成和修复增强。

## 7. AI 到底做了什么？

AI 不是只生成一段代码，而是参与完整流程：Planner 拆解任务语义，Retriever 检索 Prompt/Skill/Benchmark notes/failure cases，Coder 生成候选，Fixer 根据失败日志生成修复计划，Judge/Reporter 汇总候选排序和证据报告。当前已有 Agent Trace、AI 资产使用报告、候选元数据、修复记录和消融准备报告作为过程证据。

## 8. 如何量化 AI 技术贡献？

答辩中建议按五个变体解释：模板生成、RAG 注入、修复增强、真实 LLM 生成、真实 NPU 闭环。当前可量化的是本地过程证据，例如 13 个 case、52 条候选记录、440 次检索资产记录、1446 次资产引用和 3 条修复记录。真正的正确率/性能提升贡献，需要真实 NPU runner 回传后对比 RAG 前后、修复前后和 LLM 后端前后指标。

## 9. Skill Library 为什么不是普通文档？

因为它会被 Retriever/Fixer 实际检索并写入候选元数据。也就是说 `skills/`、`prompts/`、failure cases 不是答辩附件，而是生成上下文的一部分。`outputs/reports/ai_asset_usage.md` 用于证明哪些资产被引用、覆盖了哪些任务、哪些资产还没被用上。

## 10. 正确性验证标准是什么？

官方 lite Benchmark 要求 `ModelNew.__init__` 与 `get_init_inputs()` 对齐，`ModelNew.forward` 与 `get_inputs()` 对齐。输出必须在类型、数量、shape 上匹配参考实现，数值上同时满足 `max_abs_diff <= 1e-2` 和 `max_rel_diff <= 1e-2`。不正确的 case 不进入正式性能计分。

## 11. 性能指标怎么计算？

基础指标是 `speedup = baseline_time / solution_time`。本项目同时输出 `latency_ms`、`baseline_latency_ms`、`speedup_i`、`fast_1.0/1.1/1.2`。新增的 `official_score_summary` 会按官方思路把 speedup 映射到 raw score，再乘以 t1/t2/t3 的 tier 权重，形成 task-best 加权分。真实 NPU 前，该分数只能作为工程排序预演。

## 12. 为什么报告里反复强调本地结果不能当成绩？

因为本地机器没有真实昇腾 NPU、`torch_npu`、MindSpore/AKG 完整运行时。本地 CPU fixture 可以验证指标聚合、修复流程和报告生成，但不能证明 NPU correctness/performance。项目故意把证据等级写清楚，是为了避免答辩时过度声称。

## 13. 当前项目已经完成了什么？

本地已完成 13 个 lite Benchmark 的静态候选覆盖，`rag_agent_cand1..4` 和 repaired group 打包校验，Agent Trace/RAG 报告，AI 资产使用报告，AI 贡献/消融准备报告，候选 Judge/Profiler 报告，官方评分摘要，项目书初稿，资源/API 申请包，云端交接包，网页 PPT 和 Demo 脚本。

## 14. 当前最大缺口是什么？

最大缺口不是本地代码，而是真实外部证据：真实昇腾 NPU 官方 runner 尚未跑通，P0 真实 `Pass@4` 尚未获得，真实 NPU failure cases 尚未进入 failure library，真实性能指标尚不能用于复赛报告。开发审计中的 4 个 final gates 正是这四项。

## 15. 云端交接包有什么作用？

`outputs/cloud_handoff/npu_cloud_handoff.tar.gz` 用于把代码、候选包、官方 Benchmark、runbook、报告、metrics、SHA256 manifest 和云端执行命令一次性交给真实 NPU 云主机。它证明材料可移交、可复现、可校验，但不等于正确性或性能成绩。

## 16. 为什么需要证据导入和受控晋升？

真实 runner 结果可能从云端回传，也可能包含弱证据或失败日志。如果人工复制覆盖报告，容易丢失来源。项目采用隔离导入、SHA256 校验、`accepted_for_competition_metrics` 检查和 promotion manifest，只允许白名单路径被更新。这样正式指标能追溯到原始证据包。

## 17. 修复闭环如何工作？

第一轮 runner 得到失败后，`export_failure_cases.py` 导出失败案例，Fixer 根据错误类型、误差、shape/dtype 和日志生成修复计划，RepairGenerator 生成 `rag_agent_repaired_group_cand1..4`，再用官方 runner 复测。只有真实 NPU 失败和复测结果才能证明修复收益。

## 18. 如何扩展到新算子？

先同步或编写 Benchmark manifest，确保任务有 `Model`、`get_inputs()`、`get_init_inputs()`。然后补充 benchmark note、相关 Skill 和 Prompt 约束，让 Planner/Retriever 能理解算子语义。生成候选后走静态校验、runner、失败导出、修复和报告链路。新增算子最好先从 t1/t2 低风险任务开始，再扩展到 t3 高权重任务。

## 19. 如果模型 API 不可用怎么办？

当前系统保留 openai-compatible 后端和 readiness/smoke-test 报告。没有 API 时，可以先用规则模板、RAG 元数据和 fixture 验证工程链路；但不能声称真实 LLM 生成。获得模型 API 后，需要运行 `python scripts/check_llm_backend.py --smoke-test`，再生成真实 LLM 候选元数据。

## 20. 如果 NPU 首跑失败，答辩怎么处理？

不要隐瞒失败。展示 `outputs/cloud_flow_logs/`、环境报告、第一失败步骤、失败原因分类和下一步修复计划。失败本身也可以转化为工程资产：failure case、Fixer 规则、runbook 更新和风险复盘。只要证据边界清楚，负结果也能证明方案严谨。

## 21. 项目如何保证可复现？

README、`docs/reproduction.md`、`docs/npu_cloud_runbook.md`、`CLOUD_COMMANDS.md` 和 handoff manifest 给出从本地门禁、候选生成、云端运行、证据回传到报告晋升的命令路径。所有关键报告都有 JSON 和 Markdown 两种形态，方便机器读取和人工答辩。

## 22. 最终什么时候能说项目完成？

只有当 `scripts/audit_development_plan.py` 显示 `can_mark_goal_complete=true`，并且 4 个真实 NPU final gates 都关闭后，才能说比赛级完成。当前本地状态是工程链路和材料基本齐备，但真实 NPU 官方 runner 证据仍未完成。

## 23. 如果评委问“你是不是主要靠规则模板，不是 AI？”怎么回答？

可以坦诚回答：当前本地环境下，候选代码主体以规则模板为主，这是为了先保证官方提交格式、候选组 `Pass@4` 和上云链路稳定；AI 过程证据体现在 RAG、Skill、Prompt、Trace、Fixer、Judge 和报告体系。真实模型 API 接入后，会用同一套审计机制区分 fixture、规则模板和 verified LLM candidate，避免混淆贡献来源。

## 24. 如果评委问“为什么不直接手写高性能算子？”怎么回答？

本赛题重点不是单点手写，而是探索 AI/Agent 在算子生成、验证、修复和资产沉淀中的作用。手写高性能算子可以作为参考或种子，但项目价值在于把经验转成可检索 Skill、Prompt、failure cases 和自动化验证闭环，让后续新算子能复用这套流程。

## 25. 答辩时最应该主动强调什么？

主动强调三点：第一，AKG/AIKG-first 是为了对齐赛题生态和官方 runner；第二，`Pass@4` 采用 4 个官方可评测队伍，不伪造指标；第三，本地证据和真实 NPU 证据严格分级，只有受控晋升后的真实 runner 结果才会写成比赛指标。
