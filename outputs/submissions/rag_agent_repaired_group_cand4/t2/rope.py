import torch
import torch.nn as nn

try:
    import torch_npu
except Exception:
    torch_npu = None


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, x, cos, sin):
        if torch_npu is not None and hasattr(torch_npu, "npu_rotary_mul"):
            return torch_npu.npu_rotary_mul(x, cos, sin)
        x1, x2 = torch.chunk(x, 2, dim=-1)
        rotated = torch.cat((-x2, x1), dim=-1)
        return cos * x + sin * rotated
