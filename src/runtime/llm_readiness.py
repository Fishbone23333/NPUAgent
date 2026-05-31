from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agents.llm_backend import LLMRequest, extract_python_code, make_llm_backend


OPENAI_COMPATIBLE_ENV_VARS = [
    "NPUAGENT_LLM_BASE_URL",
    "NPUAGENT_LLM_API_KEY",
    "NPUAGENT_LLM_MODEL",
]
OPTIONAL_ENV_VARS = [
    "NPUAGENT_LLM_TIMEOUT",
    "NPUAGENT_LLM_TEMPERATURE",
]


@dataclass(frozen=True)
class EnvVarCheck:
    name: str
    present: bool
    display_value: str
    required: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_env_display(name: str, value: str | None) -> str:
    if not value:
        return "<missing>"
    if "KEY" in name or "TOKEN" in name or "SECRET" in name:
        return f"<set:{len(value)} chars>"
    return value


def collect_env_status(backend: str) -> list[EnvVarCheck]:
    normalized = backend.lower().replace("_", "-")
    if normalized not in {"openai-compatible", "openai"}:
        return []
    checks = [
        EnvVarCheck(
            name=name,
            present=bool(os.environ.get(name)),
            display_value=safe_env_display(name, os.environ.get(name)),
            required=True,
        )
        for name in OPENAI_COMPATIBLE_ENV_VARS
    ]
    checks.extend(
        EnvVarCheck(
            name=name,
            present=bool(os.environ.get(name)),
            display_value=safe_env_display(name, os.environ.get(name)),
            required=False,
        )
        for name in OPTIONAL_ENV_VARS
    )
    return checks


def build_smoke_request() -> LLMRequest:
    return LLMRequest(
        benchmark_id="llm_backend_smoke",
        strategy="api_smoke_test",
        system_prompt=(
            "你是算子代码生成 smoke test。只返回一个最小 PyTorch ModelNew Python 文件，不要解释。"
        ),
        user_prompt=(
            "Return Python code for an identity operator with class ModelNew and forward(self, input_tensor)."
        ),
        metadata={"purpose": "verify_openai_compatible_llm_backend"},
    )


def check_llm_backend_readiness(
    *,
    backend_name: str,
    smoke_test: bool = False,
) -> dict[str, Any]:
    env_checks = collect_env_status(backend_name)
    required_missing = [item.name for item in env_checks if item.required and not item.present]
    normalized = backend_name.lower().replace("_", "-")
    payload: dict[str, Any] = {
        "created_at_utc": utc_now(),
        "backend": backend_name,
        "smoke_test_requested": smoke_test,
        "env": [item.to_dict() for item in env_checks],
        "missing_required_env": required_missing,
        "config_complete": not required_missing,
        "smoke_passed": False,
        "code_extract_ok": False,
        "backend_verified_for_competition": False,
        "provider": None,
        "model": None,
        "latency_ms": None,
        "error": None,
        "npu_score_boundary": (
            "LLM readiness is AI workflow evidence only. A real LLM candidate counts in the development audit only "
            "after an openai-compatible backend call succeeds and candidate llm_metadata.backend_verified=true."
        ),
    }

    if normalized == "fixture":
        backend = make_llm_backend("fixture")
        response = backend.generate(build_smoke_request())
        code = extract_python_code(response.text)
        payload.update(
            {
                "status": "fixture_ready",
                "provider": response.provider,
                "model": response.model,
                "latency_ms": response.latency_ms,
                "smoke_passed": True,
                "code_extract_ok": bool(code),
                "backend_verified_for_competition": False,
                "response_metadata": response.metadata,
            }
        )
        return payload

    if normalized not in {"openai-compatible", "openai"}:
        payload.update({"status": "unsupported_backend", "error": f"Unsupported backend: {backend_name}"})
        return payload

    backend = make_llm_backend("openai-compatible")
    payload.update({"provider": getattr(backend, "provider", None), "model": getattr(backend, "model", None)})
    if required_missing:
        payload.update(
            {
                "status": "missing_env",
                "error": "Missing required model API environment variables.",
            }
        )
        return payload

    if not smoke_test:
        payload.update(
            {
                "status": "configured_not_verified",
                "error": "Environment is configured, but no smoke test was requested.",
            }
        )
        return payload

    try:
        response = backend.generate(build_smoke_request())
        code = extract_python_code(response.text)
        code_ok = bool(code)
        payload.update(
            {
                "status": "verified" if code_ok else "response_without_modelnew",
                "provider": response.provider,
                "model": response.model,
                "latency_ms": response.latency_ms,
                "smoke_passed": True,
                "code_extract_ok": code_ok,
                "backend_verified_for_competition": bool(response.backend_verified and code_ok),
                "response_metadata": response.metadata,
            }
        )
    except Exception as exc:  # pragma: no cover - exact network failure types vary by provider.
        payload.update(
            {
                "status": "smoke_failed",
                "error": str(exc),
                "backend_verified_for_competition": False,
            }
        )
    return payload


def render_llm_readiness_report(payload: dict[str, Any]) -> str:
    lines = [
        "# LLM Backend Readiness",
        "",
        f"- status: `{payload.get('status')}`",
        f"- backend: `{payload.get('backend')}`",
        f"- provider: `{payload.get('provider')}`",
        f"- model: `{payload.get('model')}`",
        f"- config_complete: `{payload.get('config_complete')}`",
        f"- smoke_test_requested: `{payload.get('smoke_test_requested')}`",
        f"- smoke_passed: `{payload.get('smoke_passed')}`",
        f"- code_extract_ok: `{payload.get('code_extract_ok')}`",
        f"- backend_verified_for_competition: `{payload.get('backend_verified_for_competition')}`",
        f"- latency_ms: `{payload.get('latency_ms')}`",
        f"- error: `{payload.get('error')}`",
        "",
        "## Environment",
        "",
        "| name | required | present | display_value |",
        "| --- | --- | --- | --- |",
    ]
    for item in payload.get("env", []):
        lines.append(
            "| "
            f"`{item.get('name')}` | "
            f"{item.get('required')} | "
            f"{item.get('present')} | "
            f"`{item.get('display_value')}` |"
        )

    missing = payload.get("missing_required_env", [])
    lines.extend(["", "## Missing Required Env", ""])
    if missing:
        for name in missing:
            lines.append(f"- `{name}`")
    else:
        lines.append("- none")

    lines.extend(["", f"> {payload.get('npu_score_boundary')}", ""])
    return "\n".join(lines)


def write_llm_readiness_outputs(
    *,
    payload: dict[str, Any],
    json_output: Path,
    report_output: Path,
) -> None:
    json_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.parent.mkdir(parents=True, exist_ok=True)
    json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_output.write_text(render_llm_readiness_report(payload), encoding="utf-8")
