from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.project_book_audit import build_project_book_audit, render_project_book_audit


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit the MindSpore competition project-book docx content.")
    parser.add_argument(
        "--docx",
        type=Path,
        action="append",
        default=None,
        help="Project book candidate. Can be passed multiple times.",
    )
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "project_book_audit.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "project_book_audit.md")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    docx_paths = args.docx or [
        ROOT / "CCF开源创新大赛-MindSpore赛道项目书_初稿.docx",
        ROOT / "CCF开源创新大赛-MindSpore赛道项目书.docx",
    ]
    payload = build_project_book_audit(docx_paths)
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_project_book_audit(payload), encoding="utf-8")

    print(f"status={payload['status']}")
    print(f"technical_content_ready={payload['technical_content_ready']}")
    print(f"submit_ready={payload['submit_ready']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["technical_content_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
