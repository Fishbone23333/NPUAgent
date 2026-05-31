from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one real Benchmark case correctness check.")
    parser.add_argument("--case", default="t1_gelu", help="Benchmark id, for example t1_gelu.")
    parser.add_argument("--team", default="rule_based_agent")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "metrics")
    parser.add_argument("--rtol", type=float, default=1e-2)
    parser.add_argument("--atol", type=float, default=1e-2)
    parser.add_argument("--require-torch", action="store_true")
    return parser.parse_args()


def load_module(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalize_outputs(torch_module, outputs: Any) -> list[Any]:
    if isinstance(outputs, torch_module.Tensor):
        return [outputs]
    if isinstance(outputs, (tuple, list)):
        return list(outputs)
    raise TypeError(f"Unsupported output type: {type(outputs)}")


def compare_outputs(torch_module, ref_outputs: Any, sol_outputs: Any, *, atol: float, rtol: float) -> dict[str, Any]:
    ref_list = normalize_outputs(torch_module, ref_outputs)
    sol_list = normalize_outputs(torch_module, sol_outputs)
    if len(ref_list) != len(sol_list):
        return {
            "correct_i": False,
            "max_abs_error": None,
            "max_rel_error": None,
            "detail": f"output count mismatch: ref={len(ref_list)}, sol={len(sol_list)}",
        }

    max_abs = 0.0
    max_rel = 0.0
    for index, (ref_tensor, sol_tensor) in enumerate(zip(ref_list, sol_list)):
        if ref_tensor.shape != sol_tensor.shape:
            return {
                "correct_i": False,
                "max_abs_error": None,
                "max_rel_error": None,
                "detail": f"shape mismatch at output {index}: ref={ref_tensor.shape}, sol={sol_tensor.shape}",
            }
        ref_float = ref_tensor.float()
        sol_float = sol_tensor.float()
        abs_diff = (ref_float - sol_float).abs()
        rel_diff = abs_diff / (ref_float.abs() + 1e-8)
        max_abs = max(max_abs, abs_diff.max().item())
        max_rel = max(max_rel, rel_diff.max().item())

    return {
        "correct_i": (max_abs <= atol) and (max_rel <= rtol),
        "max_abs_error": max_abs,
        "max_rel_error": max_rel,
        "detail": "PASS" if (max_abs <= atol and max_rel <= rtol) else "numeric mismatch",
    }


def write_result(output_dir: Path, team: str, case_id: str, payload: dict[str, Any]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"single_case_correctness_{team}_{case_id}.json"
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    if args.case not in task_by_id:
        raise KeyError(f"Unknown benchmark id: {args.case}")

    task = task_by_id[args.case]
    ref_path = ROOT / task["problem_path"]
    sol_path = args.submissions_dir / args.team / task["tier"] / f"{task['op_name']}.py"
    payload: dict[str, Any] = {
        "benchmark_id": args.case,
        "team": args.team,
        "reference_path": str(ref_path),
        "solution_path": str(sol_path),
        "rtol": args.rtol,
        "atol": args.atol,
    }

    try:
        import torch
    except ModuleNotFoundError as exc:
        payload.update(
            {
                "status": "skipped_missing_torch",
                "correct_i": None,
                "error_type": "missing_dependency",
                "detail": str(exc),
            }
        )
        output_path = write_result(args.output_dir, args.team, args.case, payload)
        print(f"Wrote skipped correctness result: {output_path}")
        return 2 if args.require_torch else 0

    ref_module = load_module(ref_path, f"ref_{args.case}")
    sol_module = load_module(sol_path, f"sol_{args.team}_{args.case}")

    ref_model = ref_module.Model(*ref_module.get_init_inputs())
    sol_model = sol_module.ModelNew(*ref_module.get_init_inputs())
    ref_model.eval()
    sol_model.eval()

    with torch.no_grad():
        inputs = ref_module.get_inputs()
        ref_outputs = ref_model(*inputs)
        sol_outputs = sol_model(*inputs)

    payload.update(
        {
            "status": "completed",
            "error_type": None,
            **compare_outputs(torch, ref_outputs, sol_outputs, atol=args.atol, rtol=args.rtol),
        }
    )
    output_path = write_result(args.output_dir, args.team, args.case, payload)
    print(f"Wrote correctness result: {output_path}")
    print(f"correct_i={payload['correct_i']} detail={payload['detail']}")
    return 0 if payload["correct_i"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

