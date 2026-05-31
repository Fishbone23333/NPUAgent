from __future__ import annotations

import importlib
import importlib.metadata
import platform
import sys
from datetime import datetime
from typing import Any


def _module_version(module_name: str, module: Any | None) -> str | None:
    for distribution_name in (module_name, module_name.replace("_", "-")):
        try:
            return importlib.metadata.version(distribution_name)
        except importlib.metadata.PackageNotFoundError:
            pass
    if module is not None:
        version = getattr(module, "__version__", None)
        if version is not None:
            return str(version)
    return None


def probe_module(module_name: str) -> dict[str, Any]:
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # pragma: no cover - exact import failures are environment-specific.
        return {
            "available": False,
            "version": None,
            "error": f"{type(exc).__name__}: {exc}",
        }
    return {
        "available": True,
        "version": _module_version(module_name, module),
        "error": None,
    }


def probe_torch_npu() -> dict[str, Any]:
    result = probe_module("torch")
    result.update(
        {
            "has_npu_attr": False,
            "npu_available": False,
            "npu_device_count": None,
            "npu_device_name": None,
        }
    )
    if not result["available"]:
        return result

    torch = importlib.import_module("torch")
    npu = getattr(torch, "npu", None)
    result["has_npu_attr"] = npu is not None
    if npu is None:
        return result

    try:
        result["npu_available"] = bool(npu.is_available())
    except Exception as exc:  # pragma: no cover - depends on Ascend runtime state.
        result["npu_available"] = False
        result["npu_error"] = f"{type(exc).__name__}: {exc}"

    try:
        result["npu_device_count"] = int(npu.device_count())
    except Exception:
        result["npu_device_count"] = None

    try:
        if result["npu_available"]:
            result["npu_device_name"] = str(npu.get_device_name(0))
    except Exception:
        result["npu_device_name"] = None

    return result


def probe_runtime_environment() -> dict[str, Any]:
    torch_info = probe_torch_npu()
    modules = {
        "torch": torch_info,
        "torch_npu": probe_module("torch_npu"),
        "mindspore": probe_module("mindspore"),
        "akg": probe_module("akg"),
    }
    return {
        "timestamp": datetime.now().isoformat(),
        "python": {
            "version": sys.version,
            "executable": sys.executable,
        },
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "platform": platform.platform(),
        },
        "modules": modules,
        "npu": {
            "torch_has_npu_attr": torch_info.get("has_npu_attr", False),
            "torch_npu_available": torch_info.get("npu_available", False),
            "device_count": torch_info.get("npu_device_count"),
            "device_name": torch_info.get("npu_device_name"),
        },
        "ready_for_official_runner": bool(
            torch_info.get("available")
            and modules["torch_npu"]["available"]
            and torch_info.get("npu_available")
        ),
    }


def render_environment_report(payload: dict[str, Any]) -> str:
    modules = payload["modules"]
    npu = payload["npu"]
    lines = [
        "# NPU Runtime Environment",
        "",
        f"- timestamp: `{payload['timestamp']}`",
        f"- python: `{payload['python']['version'].splitlines()[0]}`",
        f"- executable: `{payload['python']['executable']}`",
        f"- platform: `{payload['platform']['platform']}`",
        f"- ready_for_official_runner: `{payload['ready_for_official_runner']}`",
        "",
        "## Modules",
        "",
        "| module | available | version | error |",
        "| --- | --- | --- | --- |",
    ]
    for name, info in modules.items():
        error = str(info.get("error") or "").replace("|", "\\|")
        lines.append(f"| `{name}` | {info.get('available')} | `{info.get('version')}` | {error} |")

    lines.extend(
        [
            "",
            "## NPU",
            "",
            f"- torch_has_npu_attr: `{npu['torch_has_npu_attr']}`",
            f"- torch_npu_available: `{npu['torch_npu_available']}`",
            f"- device_count: `{npu['device_count']}`",
            f"- device_name: `{npu['device_name']}`",
            "",
        ]
    )
    if not payload["ready_for_official_runner"]:
        lines.extend(
            [
                "当前环境不满足官方 NPU runner 的最小条件。请在昇腾 NPU 云资源中确认 `torch`、`torch_npu`、CANN 和设备可用后再运行正式 Benchmark。",
                "",
            ]
        )
    return "\n".join(lines)
