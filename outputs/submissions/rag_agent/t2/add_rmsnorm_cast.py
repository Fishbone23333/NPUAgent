import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, epsilon=1e-6, target_dtype=torch.float16):
        super(ModelNew, self).__init__()
        self.epsilon = epsilon
        self.target_dtype = target_dtype

    def forward(self, x, residual, gamma):
        x_added = x + residual
        variance = x_added.pow(2).mean(dim=-1, keepdim=True)
        normalized = x_added * torch.rsqrt(variance + self.epsilon)
        return (normalized * gamma).to(self.target_dtype)
