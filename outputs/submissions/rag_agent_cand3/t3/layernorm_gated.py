import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, eps=1e-6, norm_before_gate=True, is_rms_norm=True):
        super(ModelNew, self).__init__()
        self.eps = eps
        self.norm_before_gate = norm_before_gate
        self.is_rms_norm = is_rms_norm

    def forward(self, x, weight, z=None):
        if self.is_rms_norm:
            centered = x
            variance = centered.pow(2).mean(dim=-1, keepdim=True)
        else:
            centered = x - x.mean(dim=-1, keepdim=True)
            variance = centered.pow(2).mean(dim=-1, keepdim=True)
        normalized = centered * torch.rsqrt(variance + self.eps) * weight
        if z is None:
            return normalized
        gate = torch.sigmoid(z)
        return normalized * gate if self.norm_before_gate else (x * gate) * torch.rsqrt((x * gate).pow(2).mean(dim=-1, keepdim=True) + self.eps) * weight
