import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, x, bias):
        scaled = torch.add(x, x)
        return torch.sum(torch.sigmoid(scaled + bias), dim=-1, keepdim=True)
