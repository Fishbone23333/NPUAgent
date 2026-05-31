from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from agents.planner import OperatorPlan


@dataclass(frozen=True)
class LLMRequest:
    benchmark_id: str
    strategy: str
    system_prompt: str
    user_prompt: str
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LLMResponse:
    provider: str
    model: str
    text: str
    latency_ms: float
    backend_verified: bool
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LLMBackend(Protocol):
    provider: str
    model: str
    backend_verified: bool

    def generate(self, request: LLMRequest) -> LLMResponse:
        ...


def compact_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def build_candidate_prompt(
    *,
    plan: OperatorPlan,
    task: dict[str, Any],
    retrieved_context: list[dict[str, Any]],
    strategy: str,
) -> LLMRequest:
    system_prompt = (
        "你是 AKG/AIKG 算子候选代码生成 Agent。只输出一个可提交的 Python 文件内容，"
        "必须包含 ModelNew 类和 forward 方法；不要输出解释性长文。"
    )
    context_lines = []
    for item in retrieved_context[:8]:
        context_lines.append(
            f"- {item.get('path')}: {item.get('title') or item.get('asset_id')} "
            f"(reason={item.get('reason') or 'search'}, score={item.get('score')})"
        )
    user_prompt = "\n".join(
        [
            f"Benchmark: {plan.benchmark_id}",
            f"Operator: {plan.op_name}",
            f"Operator type: {plan.op_type}",
            f"Strategy: {strategy}",
            f"DType: {plan.dtype}",
            f"Input shapes: {compact_json(plan.input_shapes)}",
            f"Output shape: {compact_json(plan.output_shape)}",
            f"Forward args: {compact_json(task.get('forward_args', []))}",
            f"Init args: {compact_json(task.get('init_args', []))}",
            f"Task doc: {task.get('doc') or ''}",
            "Generation hints:",
            *[f"- {hint}" for hint in plan.generation_hints],
            "Validation hints:",
            *[f"- {hint}" for hint in plan.validation_hints],
            "Performance hints:",
            *[f"- {hint}" for hint in plan.performance_hints],
            "Retrieved context assets:",
            *(context_lines or ["- none"]),
            "",
            "Return only Python code. If using torch_npu, include a safe fallback path.",
        ]
    )
    return LLMRequest(
        benchmark_id=plan.benchmark_id,
        strategy=strategy,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        metadata={
            "task": {
                "benchmark_id": task.get("benchmark_id"),
                "tier": task.get("tier"),
                "op_name": task.get("op_name"),
                "op_type": task.get("op_type"),
                "forward_args": task.get("forward_args", []),
                "init_args": task.get("init_args", []),
            },
            "retrieved_context_count": len(retrieved_context),
        },
    )


def build_repair_prompt(
    *,
    task: dict[str, Any],
    suggestion: dict[str, Any],
    retrieved_context: list[dict[str, Any]],
    original_code: str | None = None,
) -> LLMRequest:
    benchmark_id = str(suggestion.get("benchmark_id") or task.get("benchmark_id") or "unknown")
    strategy = f"repair_{suggestion.get('error_type') or 'unknown'}"
    system_prompt = (
        "你是 AKG/AIKG 算子修复 Agent。根据失败日志、Fixer 建议和检索到的 Skill/Prompt，"
        "只输出一个修复后的 Python 文件内容，必须包含 ModelNew 类和 forward 方法。"
    )
    context_lines = []
    for item in retrieved_context[:8]:
        context_lines.append(
            f"- {item.get('path')}: {item.get('title') or item.get('asset_id')} "
            f"(reason={item.get('reason') or 'search'}, score={item.get('score')})"
        )
    correctness_details = suggestion.get("correctness_details") or suggestion.get("runner_details") or {}
    user_prompt = "\n".join(
        [
            f"Benchmark: {benchmark_id}",
            f"Operator: {task.get('op_name')}",
            f"Operator type: {task.get('op_type')}",
            f"Tier: {task.get('tier')}",
            f"DType: {task.get('dtype')}",
            f"Forward args: {compact_json(task.get('forward_args', []))}",
            f"Init args: {compact_json(task.get('init_args', []))}",
            f"Failure candidate: {suggestion.get('candidate_id')}",
            f"Error type: {suggestion.get('error_type')}",
            f"Severity: {suggestion.get('severity')}",
            f"Summary: {suggestion.get('summary')}",
            "Likely causes:",
            *[f"- {item}" for item in suggestion.get("likely_causes", [])],
            "Required repair actions:",
            *[f"- {item}" for item in suggestion.get("actions", [])],
            "Regression tests to preserve:",
            *[f"- {item}" for item in suggestion.get("regression_tests", [])],
            f"Prompt hint: {suggestion.get('prompt_hint')}",
            f"Correctness details: {compact_json(correctness_details)}",
            "Retrieved context assets:",
            *(context_lines or ["- none"]),
            "Original candidate code:",
            original_code or "<not available>",
            "",
            "Return only repaired Python code. Prefer reference-equivalent correctness before performance.",
        ]
    )
    return LLMRequest(
        benchmark_id=benchmark_id,
        strategy=strategy,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        metadata={
            "task": {
                "benchmark_id": task.get("benchmark_id"),
                "tier": task.get("tier"),
                "op_name": task.get("op_name"),
                "op_type": task.get("op_type"),
                "forward_args": task.get("forward_args", []),
                "init_args": task.get("init_args", []),
            },
            "suggestion": {
                "candidate_id": suggestion.get("candidate_id"),
                "error_type": suggestion.get("error_type"),
                "severity": suggestion.get("severity"),
                "actions": suggestion.get("actions", []),
            },
            "retrieved_context_count": len(retrieved_context),
            "has_original_code": bool(original_code),
        },
    )


def extract_python_code(text: str) -> str | None:
    fence = re.search(r"```(?:python|py)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
    code = fence.group(1).strip() if fence else text.strip()
    if "class ModelNew" not in code or "forward" not in code:
        return None
    return code.rstrip() + "\n"


class FixtureLLMBackend:
    provider = "fixture"
    model = "fixture-codegen"
    backend_verified = False

    def __init__(self, code_by_benchmark: dict[str, str] | None = None):
        self.code_by_benchmark = code_by_benchmark or {}

    def generate(self, request: LLMRequest) -> LLMResponse:
        start = time.perf_counter()
        code = self.code_by_benchmark.get(
            request.benchmark_id,
            "\n".join(
                [
                    "import torch",
                    "import torch.nn as nn",
                    "",
                    "class ModelNew(nn.Module):",
                    "    def __init__(self):",
                    "        super(ModelNew, self).__init__()",
                    "",
                    "    def forward(self, input_tensor):",
                    "        return input_tensor",
                    "",
                ]
            ),
        )
        return LLMResponse(
            provider=self.provider,
            model=self.model,
            text=code,
            latency_ms=(time.perf_counter() - start) * 1000,
            backend_verified=self.backend_verified,
            metadata={"mode": "offline_fixture", "request": request.to_dict()},
        )


class OpenAICompatibleBackend:
    provider = "openai_compatible"

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: int = 120,
        temperature: float = 0.2,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.temperature = temperature
        self.backend_verified = bool(base_url and api_key and model)

    @classmethod
    def from_env(cls) -> "OpenAICompatibleBackend":
        return cls(
            base_url=os.environ.get("NPUAGENT_LLM_BASE_URL", ""),
            api_key=os.environ.get("NPUAGENT_LLM_API_KEY", ""),
            model=os.environ.get("NPUAGENT_LLM_MODEL", ""),
            timeout=int(os.environ.get("NPUAGENT_LLM_TIMEOUT", "120")),
            temperature=float(os.environ.get("NPUAGENT_LLM_TEMPERATURE", "0.2")),
        )

    def generate(self, request: LLMRequest) -> LLMResponse:
        if not self.backend_verified:
            raise RuntimeError(
                "Missing NPUAGENT_LLM_BASE_URL, NPUAGENT_LLM_API_KEY or NPUAGENT_LLM_MODEL for real LLM generation."
            )

        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
        }
        body = json.dumps(payload).encode("utf-8")
        http_request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(http_request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM request failed: {exc}") from exc

        latency_ms = (time.perf_counter() - start) * 1000
        data = json.loads(raw)
        text = data["choices"][0]["message"]["content"]
        return LLMResponse(
            provider=self.provider,
            model=self.model,
            text=text,
            latency_ms=latency_ms,
            backend_verified=True,
            metadata={
                "base_url": self.base_url,
                "usage": data.get("usage", {}),
                "finish_reason": data.get("choices", [{}])[0].get("finish_reason"),
                "request": request.to_dict(),
            },
        )


def make_llm_backend(name: str) -> LLMBackend:
    normalized = name.lower().replace("_", "-")
    if normalized == "fixture":
        return FixtureLLMBackend()
    if normalized in {"openai-compatible", "openai"}:
        return OpenAICompatibleBackend.from_env()
    raise ValueError(f"Unsupported LLM backend: {name}")
