from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

from agents.coder import CoderAgent
from agents.llm_backend import extract_python_code, build_candidate_prompt
from agents.planner import PlannerAgent
from agents.retriever import RetrieverAgent
from benchmark.manifest import load_manifest


REQUESTS_FILE = "llm_codegen_requests.jsonl"
MANIFEST_FILE = "TASK_PACKAGE_MANIFEST.json"
REPORT_FILE = "LLM_CODEGEN_TASKS.md"


def jsonl_records(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped:
                continue
            records.append(json.loads(stripped))
    return records


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def selected_task_ids(manifest: dict[str, Any], cases: list[str] | None) -> list[str]:
    if cases:
        return cases
    return [str(task["benchmark_id"]) for task in manifest.get("tasks", [])]


def build_llm_codegen_task_package(
    *,
    root: Path,
    manifest_path: Path,
    cases: list[str] | None = None,
    candidate_count: int = 4,
    retrieval_limit: int = 5,
) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    task_ids = selected_task_ids(manifest, cases)

    planner = PlannerAgent()
    retriever = RetrieverAgent(root)
    coder = CoderAgent()

    records: list[dict[str, Any]] = []
    missing_cases: list[str] = []
    for benchmark_id in task_ids:
        task = task_by_id.get(benchmark_id)
        if task is None:
            missing_cases.append(benchmark_id)
            continue
        plan = planner.plan(task)
        context = retriever.retrieve(task, plan, limit=retrieval_limit)
        drafts = coder.draft_candidates(plan, count=candidate_count)
        for index, draft in enumerate(drafts, start=1):
            request = build_candidate_prompt(
                plan=plan,
                task=task,
                retrieved_context=context.results,
                strategy=draft.strategy,
            )
            request_id = f"{benchmark_id}:{draft.strategy}:{index}"
            records.append(
                {
                    "request_id": request_id,
                    "benchmark_id": benchmark_id,
                    "candidate_id": draft.candidate_id,
                    "candidate_index": index,
                    "strategy": draft.strategy,
                    "task": {
                        "benchmark_id": task["benchmark_id"],
                        "tier": task["tier"],
                        "op_name": task["op_name"],
                        "op_type": task["op_type"],
                        "dtype": task["dtype"],
                        "forward_args": task.get("forward_args", []),
                        "init_args": task.get("init_args", []),
                    },
                    "plan": asdict(plan),
                    "retrieval": asdict(context),
                    "request": request.to_dict(),
                    "instructions": {
                        "response_format": "JSONL with request_id, provider, model, text or code, backend_verified.",
                        "claim_boundary": (
                            "Set backend_verified=true only for a real configured model provider. "
                            "Fixture/manual mock responses must keep backend_verified=false."
                        ),
                    },
                }
            )

    return {
        "status": "complete" if records and not missing_cases else ("partial" if records else "missing"),
        "manifest_path": str(manifest_path),
        "selected_cases": task_ids,
        "missing_cases": missing_cases,
        "candidate_count_per_case": candidate_count,
        "retrieval_limit": retrieval_limit,
        "request_count": len(records),
        "records": records,
        "evidence_boundary": (
            "This package prepares auditable LLM code-generation requests. It is not real LLM evidence until "
            "responses are imported with backend_verified=true from a non-fixture provider."
        ),
    }


def render_llm_task_package_report(payload: dict[str, Any]) -> str:
    lines = [
        "# LLM Codegen Task Package",
        "",
        "## Summary",
        "",
        f"- status: `{payload.get('status')}`",
        f"- request_count: {payload.get('request_count', 0)}",
        f"- selected_cases: `{payload.get('selected_cases', [])}`",
        f"- missing_cases: `{payload.get('missing_cases', [])}`",
        f"- candidate_count_per_case: {payload.get('candidate_count_per_case')}",
        f"- retrieval_limit: {payload.get('retrieval_limit')}",
        "",
        "> A task package is request evidence, not model-output evidence.",
        "",
        "## Requests",
        "",
        "| request_id | case | tier | strategy | retrieved_assets |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for record in payload.get("records", []):
        lines.append(
            "| "
            f"`{record.get('request_id')}` | "
            f"`{record.get('benchmark_id')}` | "
            f"`{record.get('task', {}).get('tier')}` | "
            f"`{record.get('strategy')}` | "
            f"{len(record.get('retrieval', {}).get('results', []))} |"
        )
    lines.extend(["", f"> {payload.get('evidence_boundary')}", ""])
    return "\n".join(lines)


def write_llm_codegen_task_package(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    requests_path = output_dir / REQUESTS_FILE
    manifest_path = output_dir / MANIFEST_FILE
    report_path = output_dir / REPORT_FILE
    write_jsonl(requests_path, payload.get("records", []))
    manifest_payload = {key: value for key, value in payload.items() if key != "records"}
    manifest_payload["requests_file"] = REQUESTS_FILE
    manifest_payload["report_file"] = REPORT_FILE
    manifest_path.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(render_llm_task_package_report(payload), encoding="utf-8")
    return {
        "requests": str(requests_path),
        "manifest": str(manifest_path),
        "report": str(report_path),
    }


def response_text(record: dict[str, Any]) -> str:
    value = record.get("text")
    if value is None:
        value = record.get("code")
    return str(value or "")


def candidate_from_response(request_record: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    text = response_text(response)
    code = extract_python_code(text)
    provider = str(response.get("provider") or "unknown")
    model = str(response.get("model") or "")
    backend_verified = bool(response.get("backend_verified"))
    notes = [
        f"op={request_record.get('task', {}).get('op_name')}",
        f"type={request_record.get('task', {}).get('op_type')}",
        f"dtype={request_record.get('task', {}).get('dtype')}",
        f"llm_provider={provider}",
        f"llm_model={model}",
    ]
    if backend_verified and provider != "fixture":
        notes.append("llm backend verified by configured provider")
    else:
        notes.append("llm backend is fixture/unverified; do not count as real AI evidence")
    if code is None:
        notes.append("llm response did not contain a valid ModelNew/forward code block")

    return {
        "candidate_id": request_record.get("candidate_id"),
        "strategy": request_record.get("strategy"),
        "notes": notes,
        "source": f"llm_{provider}",
        "code": code,
        "retrieval_context": request_record.get("retrieval", {}).get("results", []),
        "llm_metadata": {
            "provider": provider,
            "model": model,
            "backend_verified": backend_verified and provider != "fixture",
            "latency_ms": response.get("latency_ms"),
            "response_metadata": response.get("metadata", {}),
            "request_id": request_record.get("request_id"),
            "request": request_record.get("request"),
        },
    }


def write_submission_file(team_dir: Path, task: dict[str, Any], code: str) -> Path:
    target_path = team_dir / str(task["tier"]) / f"{task['op_name']}.py"
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(code, encoding="utf-8")
    return target_path


def import_llm_codegen_responses(
    *,
    task_records: list[dict[str, Any]],
    response_records: list[dict[str, Any]],
    team: str = "llm_agent_imported",
    output_dir: Path | None = None,
) -> dict[str, Any]:
    request_by_id = {str(record["request_id"]): record for record in task_records}
    responses_by_request: dict[str, list[dict[str, Any]]] = {}
    unknown_response_ids: list[str] = []
    for response in response_records:
        request_id = str(response.get("request_id") or "")
        if request_id not in request_by_id:
            unknown_response_ids.append(request_id)
            continue
        responses_by_request.setdefault(request_id, []).append(response)

    grouped: dict[str, dict[str, Any]] = {}
    written_files: list[str] = []
    for request_id, responses in responses_by_request.items():
        request_record = request_by_id[request_id]
        benchmark_id = str(request_record["benchmark_id"])
        item = grouped.setdefault(
            benchmark_id,
            {
                "benchmark_id": benchmark_id,
                "task": request_record.get("task"),
                "plan": request_record.get("plan"),
                "retrieval": request_record.get("retrieval"),
                "candidates": [],
                "written_candidate": None,
            },
        )
        for response in responses:
            candidate = candidate_from_response(request_record, response)
            item["candidates"].append(candidate)
            if output_dir is not None and item["written_candidate"] is None and candidate.get("code"):
                path = write_submission_file(output_dir / team, request_record["task"], str(candidate["code"]))
                written_files.append(str(path))
                item["written_candidate"] = candidate.get("candidate_id")

    records = list(grouped.values())
    verified_count = 0
    code_count = 0
    for record in records:
        for candidate in record.get("candidates", []):
            if candidate.get("code"):
                code_count += 1
            metadata = candidate.get("llm_metadata") or {}
            if metadata.get("backend_verified") and metadata.get("provider") != "fixture":
                verified_count += 1

    if output_dir is not None:
        team_dir = output_dir / team
        team_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "team_name": team,
            "description": "Imported LLM responses. Real AI evidence only when backend_verified=true.",
            "generated_cases": [record["benchmark_id"] for record in records],
            "verified_llm_candidate_count": verified_count,
        }
        (team_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "team": team,
        "status": "complete" if records else "missing",
        "response_count": len(response_records),
        "matched_response_count": sum(len(items) for items in responses_by_request.values()),
        "unknown_response_ids": unknown_response_ids,
        "record_count": len(records),
        "candidate_count": sum(len(record.get("candidates", [])) for record in records),
        "code_candidate_count": code_count,
        "verified_llm_candidate_count": verified_count,
        "written_files": written_files,
        "records": records,
        "evidence_boundary": (
            "Imported responses become real LLM evidence only when candidate llm_metadata.backend_verified=true "
            "and provider is not fixture. This still does not prove NPU correctness or performance."
        ),
    }


def render_llm_response_import_report(payload: dict[str, Any]) -> str:
    lines = [
        "# Imported LLM Codegen Responses",
        "",
        "## Summary",
        "",
        f"- status: `{payload.get('status')}`",
        f"- team: `{payload.get('team')}`",
        f"- response_count: {payload.get('response_count', 0)}",
        f"- matched_response_count: {payload.get('matched_response_count', 0)}",
        f"- unknown_response_ids: `{payload.get('unknown_response_ids', [])}`",
        f"- record_count: {payload.get('record_count', 0)}",
        f"- candidate_count: {payload.get('candidate_count', 0)}",
        f"- code_candidate_count: {payload.get('code_candidate_count', 0)}",
        f"- verified_llm_candidate_count: {payload.get('verified_llm_candidate_count', 0)}",
        "",
        "## Cases",
        "",
        "| case | candidates | written_candidate | verified_llm_candidates |",
        "| --- | ---: | --- | ---: |",
    ]
    for record in payload.get("records", []):
        verified = [
            candidate
            for candidate in record.get("candidates", [])
            if (candidate.get("llm_metadata") or {}).get("backend_verified")
        ]
        lines.append(
            "| "
            f"`{record.get('benchmark_id')}` | "
            f"{len(record.get('candidates', []))} | "
            f"`{record.get('written_candidate')}` | "
            f"{len(verified)} |"
        )
    lines.extend(["", f"> {payload.get('evidence_boundary')}", ""])
    return "\n".join(lines)
