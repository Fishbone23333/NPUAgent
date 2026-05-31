from __future__ import annotations

import json
import re
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree


DOCX_TEXT_NAMESPACES = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}


@dataclass(frozen=True)
class BookCheck:
    name: str
    passed: bool
    detail: str
    required: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def extract_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml")
    root = ElementTree.fromstring(xml)
    texts = [node.text or "" for node in root.findall(".//w:t", DOCX_TEXT_NAMESPACES)]
    return normalize_text("\n".join(texts))


def normalize_text(text: str) -> str:
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n+", "\n", text)
    return text.strip()


def contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword.lower() in text.lower() for keyword in keywords)


def contains_all_groups(text: str, groups: dict[str, list[str]]) -> tuple[bool, list[str]]:
    missing = [name for name, keywords in groups.items() if not contains_any(text, keywords)]
    return not missing, missing


def count_placeholder_tokens(text: str) -> int:
    return sum(text.count(token) for token in ["待补充", "__________", "______", "XX", "张三", "李四"])


def build_keyword_check(name: str, text: str, groups: dict[str, list[str]], *, required: bool = True) -> BookCheck:
    passed, missing = contains_all_groups(text, groups)
    detail = "ok" if passed else f"missing={missing}"
    return BookCheck(name=name, passed=passed, detail=detail, required=required)


def audit_project_book(path: Path) -> dict[str, Any]:
    text = extract_docx_text(path)
    placeholder_count = count_placeholder_tokens(text)
    checks = [
        build_keyword_check(
            "project_identity",
            text,
            {
                "project_name": ["基于RAG与多Agent", "NPU基础算子自动生成", "算子自动生成"],
                "competition": ["MindSpore", "2026MindSpore", "开源创新大赛"],
            },
        ),
        build_keyword_check(
            "background_and_goal",
            text,
            {
                "background": ["算子开发复杂", "手工优化门槛", "知识复用", "昇腾NPU"],
                "goal": ["核心目标", "Pass@4", "正确率", "性能验证"],
            },
        ),
        build_keyword_check(
            "akg_aikg_route",
            text,
            {
                "akg": ["AKG", "AKG Kernel Agent"],
                "benchmark": ["Benchmark", "akg_kernels_bench_lite"],
            },
        ),
        build_keyword_check(
            "ai_agent_design",
            text,
            {
                "rag": ["RAG", "检索增强"],
                "agents": ["Planner Agent", "Coder Agent", "Fixer", "Judge"],
                "prompt": ["Prompt", "提示词"],
            },
        ),
        build_keyword_check(
            "correctness_and_performance",
            text,
            {
                "correctness": ["正确性", "数值比对", "Pass@4", "Pass@N"],
                "performance": ["执行时间", "吞吐量", "speedup", "性能"],
                "npu": ["昇腾NPU", "NPU环境"],
            },
        ),
        build_keyword_check(
            "skill_assets",
            text,
            {
                "skills": ["SKILL.md", "技能库", "算子开发标准"],
                "failure": ["错误修复", "失败样例", "修复规则"],
            },
        ),
        build_keyword_check(
            "timeline",
            text,
            {
                "timeline": ["2026年5月", "2026年6月", "2026年7月"],
                "deliverable": ["开源仓", "文档", "答辩材料", "验证报告"],
            },
        ),
        BookCheck(
            name="personal_info_filled",
            passed=placeholder_count == 0,
            detail=f"placeholder_count={placeholder_count}",
            required=False,
        ),
    ]

    required_checks = [check for check in checks if check.required]
    technical_content_ready = all(check.passed for check in required_checks)
    submit_ready = technical_content_ready and placeholder_count == 0
    return {
        "path": str(path),
        "text_length": len(text),
        "placeholder_count": placeholder_count,
        "technical_content_ready": technical_content_ready,
        "submit_ready": submit_ready,
        "checks": [check.to_dict() for check in checks],
        "extracted_text_preview": text[:1200],
    }


def select_best_project_book(paths: list[Path]) -> Path | None:
    existing = [path for path in paths if path.exists()]
    if not existing:
        return None

    scored: list[tuple[int, int, Path]] = []
    for path in existing:
        try:
            payload = audit_project_book(path)
        except (KeyError, zipfile.BadZipFile, ElementTree.ParseError):
            scored.append((-1, 0, path))
            continue
        score = sum(1 for check in payload["checks"] if check["required"] and check["passed"])
        scored.append((score, payload["text_length"], path))
    scored.sort(key=lambda item: (item[0], item[1], "_初稿" in item[2].name), reverse=True)
    return scored[0][2]


def build_project_book_audit(paths: list[Path]) -> dict[str, Any]:
    candidates = [str(path) for path in paths if path.exists()]
    selected = select_best_project_book(paths)
    if selected is None:
        return {
            "status": "missing",
            "candidates": candidates,
            "selected_path": None,
            "technical_content_ready": False,
            "submit_ready": False,
            "checks": [],
        }
    payload = audit_project_book(selected)
    payload["status"] = "technical_ready" if payload["technical_content_ready"] else "needs_work"
    if payload["submit_ready"]:
        payload["status"] = "submit_ready"
    payload["candidates"] = candidates
    payload["selected_path"] = str(selected)
    return payload


def render_project_book_audit(payload: dict[str, Any]) -> str:
    lines = [
        "# Project Book Audit",
        "",
        f"- status: `{payload.get('status')}`",
        f"- selected_path: `{payload.get('selected_path')}`",
        f"- technical_content_ready: `{payload.get('technical_content_ready', False)}`",
        f"- submit_ready: `{payload.get('submit_ready', False)}`",
        f"- placeholder_count: {payload.get('placeholder_count', 0)}",
        f"- text_length: {payload.get('text_length', 0)}",
        "",
        "## Checks",
        "",
        "| check | required | status | detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in payload.get("checks", []):
        status = "pass" if check.get("passed") else "fail"
        detail = str(check.get("detail", "")).replace("|", "\\|")
        lines.append(f"| `{check.get('name')}` | {check.get('required')} | {status} | {detail} |")

    lines.extend(["", "## Interpretation", ""])
    if payload.get("submit_ready"):
        lines.append("项目书技术内容和个人/团队信息均已通过基础审计，可作为提交材料继续人工复核。")
    elif payload.get("technical_content_ready"):
        lines.append("项目书技术内容已通过基础审计；仍有个人/团队信息占位符，需要提交前人工补齐。")
    else:
        lines.append("项目书仍缺少关键技术内容，需要补齐后再提交。")
    lines.append("")
    return "\n".join(lines)


def load_project_book_audit(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)
