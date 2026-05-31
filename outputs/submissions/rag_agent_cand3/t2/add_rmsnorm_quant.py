import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, epsilon=1e-6):
        super(ModelNew, self).__init__()
        self.epsilon = epsilon

    def forward(self, x, residual, gamma, scale, zero_point):
        y = x + residual
        y = y * torch.rsqrt(torch.mean(y * y, dim=-1, keepdim=True) + self.epsilon) * gamma
        return torch.clamp(torch.round(y / scale + zero_point), -128, 127).to(torch.int8)
