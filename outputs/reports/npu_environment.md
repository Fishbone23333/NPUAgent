# NPU Runtime Environment

- timestamp: `2026-05-31T10:20:31.635438`
- python: `3.13.9 | packaged by Anaconda, Inc. | (main, Oct 21 2025, 19:09:58) [MSC v.1929 64 bit (AMD64)]`
- executable: `D:\anaconda\python.exe`
- platform: `Windows-11-10.0.26200-SP0`
- ready_for_official_runner: `False`

## Modules

| module | available | version | error |
| --- | --- | --- | --- |
| `torch` | False | `None` | ModuleNotFoundError: No module named 'torch' |
| `torch_npu` | False | `None` | ModuleNotFoundError: No module named 'torch_npu' |
| `mindspore` | False | `None` | ModuleNotFoundError: No module named 'mindspore' |
| `akg` | False | `None` | ModuleNotFoundError: No module named 'akg' |

## NPU

- torch_has_npu_attr: `False`
- torch_npu_available: `False`
- device_count: `None`
- device_name: `None`

当前环境不满足官方 NPU runner 的最小条件。请在昇腾 NPU 云资源中确认 `torch`、`torch_npu`、CANN 和设备可用后再运行正式 Benchmark。
