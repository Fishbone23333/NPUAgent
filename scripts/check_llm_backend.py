from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.llm_readiness import check_llm_backend_readiness, write_llm_readiness_outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check LLM backend/API readiness for NPUAgent code generation.")
    parser.add_argument("--backend", default="openai-compatible", choices=["fixture", "openai-compatible"])
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Actually call the configured backend. Without this flag, openai-compatible only validates env vars.",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "llm_backend_readiness.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "llm_backend_readiness.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = check_llm_backend_readiness(
        backend_name=args.backend,
        smoke_test=args.smoke_test,
    )
    write_llm_readiness_outputs(
        payload=payload,
        json_output=args.json_output,
        report_output=args.report_output,
    )
    print(f"status={payload['status']}")
    print(f"backend={payload['backend']}")
    print(f"config_complete={payload['config_complete']}")
    print(f"smoke_passed={payload['smoke_passed']}")
    print(f"backend_verified_for_competition={payload['backend_verified_for_competition']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["status"] in {"fixture_ready", "missing_env", "configured_not_verified", "verified"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
