from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.project_book_audit import build_project_book_audit, extract_docx_text, render_project_book_audit


def make_docx(path: Path, text: str) -> None:
    escaped = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", '</w:t></w:r></w:p><w:p><w:r><w:t>')
    )
    document_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>{escaped}</w:t></w:r></w:p>
  </w:body>
</w:document>
"""
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", document_xml)


READY_TEXT = """
CCF开源创新大赛 MindSpore 赛道项目书
项目名称 基于RAG与多Agent协同的昇腾NPU基础算子自动生成系统
项目背景：昇腾NPU 算子开发复杂，手工优化门槛高，知识复用困难。
核心目标：在 Benchmark 上提升 Pass@4 正确率，并完成性能验证。
技术路线：以 AKG Kernel Agent 和 akg_kernels_bench_lite Benchmark 为基础。
AI方案：RAG 检索增强，Planner Agent、Coder Agent、Fixer、Judge 协同，Prompt 提示词约束输出。
验证方案：正确性、数值比对、Pass@N、执行时间、吞吐量、speedup、性能报告都在 NPU环境 记录。
资产沉淀：SKILL.md 技能库，算子开发标准，错误修复，失败样例，修复规则。
计划：2026年5月 开发原型，2026年6月 NPU验证，2026年7月 开源仓 文档 答辩材料 验证报告。
团队名称 待补充
"""


class ProjectBookAuditTest(unittest.TestCase):
    def test_extract_docx_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docx = Path(tmp) / "book.docx"
            make_docx(docx, "hello\nAKG")

            self.assertIn("AKG", extract_docx_text(docx))

    def test_project_book_technical_ready_with_personal_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docx = Path(tmp) / "book.docx"
            make_docx(docx, READY_TEXT)

            payload = build_project_book_audit([docx])
            report = render_project_book_audit(payload)

        self.assertEqual(payload["status"], "technical_ready")
        self.assertTrue(payload["technical_content_ready"])
        self.assertFalse(payload["submit_ready"])
        self.assertGreater(payload["placeholder_count"], 0)
        self.assertIn("Project Book Audit", report)

    def test_missing_project_book_is_reported(self) -> None:
        payload = build_project_book_audit([Path("missing.docx")])

        self.assertEqual(payload["status"], "missing")
        self.assertFalse(payload["technical_content_ready"])


if __name__ == "__main__":
    unittest.main()
