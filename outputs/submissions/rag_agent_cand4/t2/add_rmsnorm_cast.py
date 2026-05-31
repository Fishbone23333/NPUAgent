import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, epsilon=1e-6, target_dtype=torch.float16):
        super(ModelNew, self).__init__()
        self.epsilon = epsilon
        self.target_dtype = target_dtype

    def forward(self, x, residual, gamma):
        y = x.add(residual)
        return y.mul(torch.rsqrt(y.pow(2).mean(dim=-1, keepdim=True).add(self.epsilon))).mul(gamma).to(self.target_dtype)
