# Auto-generated baseline submission.
# It mirrors the reference Model as ModelNew to validate runner wiring.
import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, a, b):
        return torch.matmul(a, b)


def get_inputs():
    a = torch.randn(32, 8192, dtype=torch.bfloat16)
    b = torch.randn(8192, 8192, dtype=torch.bfloat16)
    return [a, b]


def get_init_inputs():
    return []
