import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, x, cos, sin):
        x1, x2 = torch.chunk(x, 2, dim=-1)
        return cos * x + sin * torch.cat((-x2, x1), dim=-1)
