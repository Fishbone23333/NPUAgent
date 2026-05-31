import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, x, bias):
        return torch.sigmoid(x * 2.0 + bias).sum(dim=-1, keepdim=True)
