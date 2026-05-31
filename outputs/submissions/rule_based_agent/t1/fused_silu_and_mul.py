import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, combined):
        hidden = combined.shape[-1] // 2
        x = combined[..., :hidden]
        y = combined[..., hidden:]
        return torch.nn.functional.silu(x) * y
