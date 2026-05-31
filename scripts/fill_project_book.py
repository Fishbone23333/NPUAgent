from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT / "CCF开源创新大赛-MindSpore赛道项目书.docx"
DEFAULT_OUT = ROOT / "CCF开源创新大赛-MindSpore赛道项目书_初稿.docx"
DEFAULT_PROFILE = ROOT / "data" / "project_profile.json"


def load_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def profile_value(profile: dict[str, Any], key: str, fallback: str) -> str:
    value = profile.get(key)
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text and "待补" not in text else fallback


def set_paragraph_text(paragraph: Any, text: str) -> None:
    paragraph.text = ""
    first = True
    for line in text.split("\n"):
        if not first:
            paragraph.add_run().add_break()
        paragraph.add_run(line)
        first = False


def set_cell_text(cell: Any, text: str) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    first = True
    for line in text.split("\n"):
        if not first:
            paragraph.add_run().add_break()
        paragraph.add_run(line)
        first = False


def build_paragraph_updates() -> dict[int, str]:
    return {
        7: (
            "本项目面向昇腾 NPU 场景下算子开发复杂、特定后端知识门槛高、失败经验难复用等问题，"
            "设计一套 AKG/AIKG-first 的算子自动生成 Agent。系统以官方 akg_kernels_bench_lite Benchmark 为核心对象，"
            "采用 RAG、多 Agent、候选组 Pass@4、官方 runner 验证、失败修复和技能库沉淀，构建从问题描述到可验证算子候选的闭环。"
            "当前本地已完成 13 个 lite Benchmark 的静态候选覆盖、四候选队伍打包、Agent Trace/RAG 证据、AI 资产使用报告、"
            "候选 Judge/Profiler 报告、资源申请包和 NPU 云端交接包。所有 correctness/performance 正式指标仍以真实昇腾 NPU 官方 runner 为准。"
        ),
        9: (
            "1. 面向官方 lite Benchmark 的 13 个 case 自动生成 ModelNew 候选，并保持 __init__/forward 接口与 get_init_inputs()/get_inputs() 对齐。\n"
            "2. 每个任务生成 4 个策略候选，展开为 rag_agent_cand1..4 四个官方 runner 可评测队伍，按 task 聚合 Pass@4。\n"
            "3. 在昇腾 NPU 云环境运行官方 runner，获得 correct_i、max_abs_diff、max_rel_diff、latency_ms、speedup_i 和 fast_p 等真实指标。\n"
            "4. 将真实失败日志沉淀为 failure cases、SKILL.md、Prompt 约束和修复规则，形成可复用的算子生成技能库。"
        ),
        13: (
            "整体架构分为七个环节：\n"
            "1. Benchmark 解析：同步 AKG br_agents 分支中的 akg_kernels_bench_lite，生成 13 个 case 的 manifest 和 tier 信息。\n"
            "2. Planner Agent：解析算子语义、输入输出、shape、dtype、broadcast、reduction 和验证重点。\n"
            "3. Retriever Agent：检索 prompts、skills、benchmark notes、failure cases，为生成候选提供上下文。\n"
            "4. Coder Agent：按 correctness_first、template_reuse、shape_specialized、performance_oriented 生成 4 类候选。\n"
            "5. Runner/Validator：本地做静态校验和流程 dry-run，云端用真实昇腾 NPU 官方 runner 生成正式证据。\n"
            "6. Fixer/Judge Agent：根据错误类型、correctness details 和性能指标生成修复建议、候选排序与下一步优化动作。\n"
            "7. Reporter：输出 Pass@4、fast_p、官方 speedup/tier 加权分、AI 贡献消融、证据晋升和答辩材料。"
        ),
        15: (
            "使用的大模型/Agent框架：以 AKG/AIKG 与 AKG Kernel Agent 思路为主线，结合 OpenAI-compatible 代码模型接口、"
            "规则模板、RAG 资产检索、多 Agent 工作流和官方 Benchmark runner。当前本地已预留真实 LLM 后端 readiness/smoke-test，"
            "未配置模型 API 时只作为 missing_env 资源状态，不计为真实 LLM 生成证据。"
        ),
        16: (
            "模型调用方式：本地先用规则模板和 fixture 后端验证工程闭环；获得模型 API 后，通过 OpenAI-compatible 后端进行 smoke-test，"
            "再生成 verified LLM candidate metadata，并与模板生成、RAG 注入、修复增强做消融对比。"
        ),
        17: (
            "提示词设计思路：围绕算子语义、ModelNew 接口、输出数量/shape/dtype、误差阈值、昇腾后端限制、候选策略、"
            "错误修复和性能优化进行结构化约束。Retriever 会把实际使用的 Prompt/Skill/failure case 写入候选元数据，"
            "通过 ai_asset_usage 与 agent_trace 报告证明 AI 辅助资产被真实调用。"
        ),
        18: (
            "若后续涉及微调或专门化训练，数据来源包括 AKG 开源仓 Benchmark、生成候选元数据、真实 NPU failure cases、"
            "修复前后 diff、Prompt/Skill 资产和官方 runner 日志。训练或检索目标优先服务于代码生成、错误定位、修复策略生成和性能优化排序。"
        ),
        20: (
            "生成的算子类型与数量计划：\n"
            "1. 当前 lite Benchmark 覆盖 13 个 case：t1 包括 gelu、fused_silu_and_mul、matmul_basic、matmul_biasadd、softmax、sigmoid_scale_sum。\n"
            "2. t2 包括 rope、add_rmsnorm_cast、add_rmsnorm_quant、moe_topk_softmax，用于展示融合、归一化、量化和路由能力。\n"
            "3. t3 包括 causal_conv1d、decode_mla、layernorm_gated，作为复赛后段高权重攻坚任务。\n"
            "4. 每个 case 默认生成 4 个候选，base/repaired 两组候选队伍均已完成本地静态覆盖和打包校验。"
        ),
        21: (
            "正确性保障机制：\n"
            "1. 生成候选必须保持 ModelNew.__init__ 与 get_init_inputs() 对齐，ModelNew.forward 与 get_inputs() 对齐。\n"
            "2. 官方正确性口径要求输出类型、数量、shape 和数值一致，max_abs_diff 与 max_rel_diff 均需不超过 1e-2。\n"
            "3. runner 导入会保留 correctness details，包括 output count、shape、dtype、atol/rtol、max_abs_diff 和 max_rel_diff。\n"
            "4. 云端结果验收会检查真实性 NPU 环境、四候选队伍完整性、任务数、correctness 字段和正确候选性能字段，防止弱证据进入正式指标。"
        ),
        22: (
            "性能优化方法：\n"
            "1. 以 correctness-first 为前提，只对正确候选计算 latency、speedup_i、fast_p 和官方 tier 加权分。\n"
            "2. Candidate Judge/Profiler 按正确性、运行状态、speedup、latency 和官方 weighted score 选择每个任务的推荐候选。\n"
            "3. 按 tier 权重排序优化队列：t1 快速闭环，t2 稳定扩展，t3 选择 1 到 2 个高价值案例深挖。\n"
            "4. 真实 NPU 回传后，用 failure cases 与 performance cases 更新 Skill Library 和 Prompt 约束。"
        ),
        24: (
            "本方案具备较强可行性。其一，AKG/AIKG-first 与赛题推荐技术底座、MindSpore 生态、官方 Benchmark 和提交格式最直接对齐；"
            "其二，本地已完成 13 个 lite Benchmark 的四候选静态覆盖、P0 readiness、Agent Trace、AI 资产使用、候选排序、官方评分摘要、"
            "云端官方流程、证据回传包和受控晋升工具；其三，项目明确区分 L0/L1 本地证据、L2 弱云端证据、L3 真实 NPU runner 证据和 L4 正式提交证据。"
            "当前主要风险是真实昇腾 NPU 资源和模型 API 尚未到位，因此项目已准备资源申请包、云端交接包和严格验收脚本，以便资源开通后快速首跑、诊断和修复。"
        ),
        29: (
            "1. 2026年5月下旬：完成赛题对齐、Benchmark manifest、RAG/多 Agent 骨架、四候选提交包、静态校验和项目书初稿。\n"
            "2. 2026年6月上旬：完成阶段 A 本地门禁、AI 资产/Trace/贡献报告、候选 Judge、资源申请包、NPU 云端交接包和云端官方 flow。\n"
            "3. 2026年6月中旬：申请并使用昇腾 NPU 云资源，运行 base group 官方 runner，获得第一批真实 correctness/performance 证据。\n"
            "4. 2026年6月下旬：基于真实失败日志生成 repaired group，完成至少一轮失败分析、修复、复测闭环。\n"
            "5. 2026年7月上旬：补齐项目书人工信息，提交初赛材料和资源申请材料，准备复赛代码仓和复现文档。\n"
            "6. 2026年7月至8月：围绕 t1/t2/t3 分层优化 Pass@4、speedup、AI 消融和答辩材料，形成最终复赛/决赛提交包。"
        ),
        32: "可附 AtomGit 账号、GitLink 主页、GitLink 项目仓库、过往项目链接、技术博客或个人作品集，提交前统一补充。",
        36: (
            "当前项目策略强调“真实证据优先”和“可复现资产沉淀”。本地工程已具备上云验证准备，但不会把 CPU fixture、dry-run 或静态校验写成比赛成绩。"
            "下一步需要补齐团队/联系人/GitLink 仓库等人工信息，使用资源申请包申请昇腾 NPU 云资源和模型 API，并上传最新 npu_cloud_handoff.tar.gz。"
            "资源开通后，按 run_npu_cloud_official_flow.py --execute 运行官方流程，回传 evidence bundle，经隔离导入和 promotion dry-run 后再把真实指标写入项目书、报告和答辩材料。"
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fill the MindSpore competition project book draft.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        from docx import Document
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "Missing dependency: python-docx. Use the bundled workspace Python runtime or install python-docx."
        ) from exc

    profile = load_json_if_exists(args.profile)
    doc = Document(str(args.source))

    cover = doc.tables[0]
    cover.cell(0, 1).text = "基于RAG与多Agent协同的昇腾NPU算子自动生成系统"
    cover.cell(1, 1).text = profile_value(profile, "team_name", "待补充（建议：NPUAgent Team）")
    cover.cell(2, 1).text = profile_value(profile, "contact_name", "待补充")
    cover.cell(3, 1).text = (
        f"邮箱：{profile_value(profile, 'contact_email', '待补充')}    "
        f"单位：{profile_value(profile, 'affiliation', '待补充')}"
    )

    for index, text in build_paragraph_updates().items():
        set_paragraph_text(doc.paragraphs[index], text)

    result_table = doc.tables[1]
    result_table.cell(1, 1).text = (
        "可运行的 AKG/AIKG-first 算子自动生成 Agent 代码，包含 Planner、Retriever、Coder、Fixer、"
        "Judge/Profiler、Reporter、候选组生成、官方 runner 编排、证据导入和受控晋升工具。"
    )
    result_table.cell(2, 1).text = (
        "提交 Benchmark 生成与验证报告，包含 13 个 lite Benchmark 的静态覆盖、四候选 Pass@4 统计、"
        "真实 NPU correctness/performance、speedup_i、fast_p、tier 加权分、失败案例和修复收益。"
    )
    result_table.cell(3, 1).text = (
        "■ 算子开发标准/指南  ■ SKILL.md 技能库  ■ Prompt 模板库  ■ 自动化验证脚本  "
        "■ 其他：failure cases、performance cases、云端 runbook、证据晋升报告、答辩 PPT 和问答"
    )

    team = doc.tables[2]
    team.cell(1, 0).text = profile_value(profile, "contact_name", "待补充")
    team.cell(1, 1).text = profile_value(profile, "affiliation", "待补充")
    team.cell(1, 2).text = "队长"
    team.cell(1, 3).text = "整体方案设计、Agent流程搭建、NPU云端验证、项目书与答辩"
    team.cell(1, 4).text = "Python、LLM/RAG、Agent工作流、工程验证；具体经历提交前补充"

    team.cell(2, 0).text = "如有成员可补充"
    team.cell(2, 1).text = "待补充"
    team.cell(2, 2).text = "成员"
    team.cell(2, 3).text = "算子候选生成、Benchmark验证、性能分析、失败修复"
    team.cell(2, 4).text = "AKG/昇腾/CANN/编译优化相关经验，提交前补充"

    team.cell(3, 0).text = "如有成员可补充"
    team.cell(3, 1).text = "待补充"
    team.cell(3, 2).text = "成员"
    team.cell(3, 3).text = "技能库、Prompt工程、RAG资产索引、报告与演示材料"
    team.cell(3, 4).text = "NLP、RAG、测试工程或文档经验，提交前补充"

    args.output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(args.output))
    print(f"Wrote project book draft: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
