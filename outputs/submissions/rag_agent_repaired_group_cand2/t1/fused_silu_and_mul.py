import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, combined):
        x, y = torch.chunk(combined, 2, dim=-1)
        return torch.nn.functional.silu(x) * y
