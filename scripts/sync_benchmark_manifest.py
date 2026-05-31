from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BENCH_DIR = ROOT / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite"
DEFAULT_OUTPUT = ROOT / "data" / "benchmark_manifest.json"


OP_TYPE_RULES = [
    ("matmul", "matmul"),
    ("softmax", "softmax"),
    ("rmsnorm", "normalization"),
    ("layernorm", "normalization"),
    ("gelu", "activation"),
    ("silu", "activation"),
    ("sigmoid", "activation"),
    ("rope", "position_embedding"),
    ("moe", "moe"),
    ("conv", "convolution"),
    ("mla", "attention"),
    ("quant", "quantization"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build NPUAgent manifest from akg_kernels_bench_lite.")
    parser.add_argument("--benchmark-dir", type=Path, default=DEFAULT_BENCH_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def relative_to_root(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def get_git_commit(path: Path) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return completed.stdout.strip() or None


def infer_op_type(op_name: str) -> str:
    for needle, op_type in OP_TYPE_RULES:
        if needle in op_name:
            return op_type
    if "add" in op_name or "mul" in op_name or "sum" in op_name:
        return "fusion"
    return "unknown"


def extract_docstring(source: str) -> str | None:
    module = ast.parse(source)
    for node in module.body:
        if isinstance(node, ast.ClassDef) and node.name == "Model":
            return ast.get_docstring(node)
    return ast.get_docstring(module)


def extract_function_args(source: str, function_name: str) -> list[str]:
    module = ast.parse(source)
    for node in module.body:
        if isinstance(node, ast.ClassDef) and node.name == "Model":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == function_name:
                    return [arg.arg for arg in item.args.args if arg.arg != "self"]
    return []


def extract_torch_shapes(source: str) -> list[list[int]]:
    shapes: list[list[int]] = []
    for match in re.finditer(r"torch\.randn\(([^)]*)\)", source):
        args = match.group(1)
        dims: list[int] = []
        for raw in args.split(","):
            item = raw.strip()
            if item.startswith("dtype="):
                break
            if item.isdigit():
                dims.append(int(item))
        if dims:
            shapes.append(dims)
    return shapes


def extract_dtypes(source: str) -> list[str]:
    return sorted(set(re.findall(r"torch\.(float16|float32|bfloat16|int8|int32|int64)", source)))


def build_task(py_path: Path, bench_dir: Path) -> dict[str, Any]:
    source = py_path.read_text(encoding="utf-8")
    tier = py_path.parent.name
    op_name = py_path.stem
    forward_args = extract_function_args(source, "forward")
    init_args = extract_function_args(source, "__init__")
    shapes = extract_torch_shapes(source)
    dtypes = extract_dtypes(source)
    dtype = dtypes[0] if dtypes else "float32"
    input_shapes = infer_input_shapes(op_name, forward_args, shapes)
    rel_problem_path = relative_to_root(py_path)
    runner_path = bench_dir / "tools" / "run_bench.py"

    return {
        "benchmark_id": f"{tier}_{op_name}",
        "tier": tier,
        "op_name": op_name,
        "op_type": infer_op_type(op_name),
        "problem_path": rel_problem_path,
        "reference_impl": "Model",
        "init_args": init_args,
        "forward_args": forward_args,
        "input_spec": [
            {
                "name": name,
                "shape": input_shapes[index] if index < len(input_shapes) else "unknown",
                "dtype": dtype,
            }
            for index, name in enumerate(forward_args)
        ],
        "output_spec": {
            "shape": "unknown_static_scan_required",
            "dtype": dtype,
        },
        "dtype": dtype,
        "shape": input_shapes[0] if input_shapes else [],
        "baseline_cmd": (
            f"python {relative_to_root(runner_path)} <submissions_dir> "
            f"--team <team_name> --output outputs/reports"
        ),
        "baseline_latency_ms": null_placeholder(),
        "tags": [tier, "real_benchmark", infer_op_type(op_name)],
        "doc": extract_docstring(source),
    }


def infer_input_shapes(op_name: str, forward_args: list[str], shapes: list[list[int]]) -> list[list[int]]:
    if op_name == "fused_silu_and_mul" and forward_args == ["combined"] and len(shapes) >= 2:
        left, right = shapes[0], shapes[1]
        if len(left) == len(right) and left[:-1] == right[:-1]:
            combined = list(left)
            combined[-1] = left[-1] + right[-1]
            return [combined]
    return shapes


def null_placeholder() -> None:
    return None


def build_manifest(bench_dir: Path) -> dict[str, Any]:
    if not bench_dir.exists():
        raise FileNotFoundError(f"Benchmark directory not found: {bench_dir}")

    tasks = []
    for tier_dir in sorted(bench_dir.glob("t*")):
        if not tier_dir.is_dir() or not tier_dir.name[1:].isdigit():
            continue
        for py_path in sorted(tier_dir.glob("*.py")):
            if py_path.name == "__init__.py":
                continue
            tasks.append(build_task(py_path, bench_dir))

    return {
        "schema_version": "0.2",
        "source": "https://atomgit.com/mindspore/akg/tree/br_agents/akg_agents/benchmark/akg_kernels_bench_lite",
        "source_commit": get_git_commit(bench_dir.parents[2]),
        "status": "real_benchmark_synced_static_scan",
        "synced_at": datetime.now(timezone.utc).isoformat(),
        "benchmark_dir": relative_to_root(bench_dir),
        "tasks": tasks,
    }


def main() -> int:
    args = parse_args()
    manifest = build_manifest(args.benchmark_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(manifest['tasks'])} tasks to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
