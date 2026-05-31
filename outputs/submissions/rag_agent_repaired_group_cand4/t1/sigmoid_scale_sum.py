import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, x, bias):
        z = x.mul(2.0).add(bias)
        return z.sigmoid().sum(dim=-1, keepdim=True)
