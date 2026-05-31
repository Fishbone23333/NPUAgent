import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, epsilon=1e-6):
        super(ModelNew, self).__init__()
        self.epsilon = epsilon

    def forward(self, x, residual, gamma, scale, zero_point):
        y = x.add(residual)
        y = y.mul(torch.rsqrt(y.pow(2).mean(dim=-1, keepdim=True).add(self.epsilon))).mul(gamma)
        return y.div(scale).add(zero_point).round().clamp(-128, 127).to(torch.int8)
