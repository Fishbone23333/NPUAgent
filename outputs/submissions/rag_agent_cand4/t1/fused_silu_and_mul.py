import torch
import torch.nn as nn

try:
    import torch_npu
except Exception:
    torch_npu = None


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, combined):
        if torch_npu is not None and hasattr(torch_npu, "npu_swiglu"):
            return torch_npu.npu_swiglu(combined, dim=-1)
        x, y = torch.chunk(combined, 2, dim=-1)
        return torch.nn.functional.silu(x) * y
