import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, epsilon=1e-6, target_dtype=torch.float16):
        super(ModelNew, self).__init__()
        self.epsilon = epsilon
        self.target_dtype = target_dtype

    def forward(self, x, residual, gamma):
        x_added = torch.add(x, residual)
        rstd = torch.rsqrt(torch.mean(x_added * x_added, dim=-1, keepdim=True) + self.epsilon)
        return (x_added * rstd * gamma).to(self.target_dtype)
