import torch
import torch.nn as nn
import torch.nn.functional as F


class ModelNew(nn.Module):
    def __init__(self, activation="silu"):
        super(ModelNew, self).__init__()
        self.activation = activation

    def forward(self, x, conv_state, weight, bias, conv_state_indices):
        x_padded = torch.cat([conv_state, x.unsqueeze(-1)], dim=-1).to(weight.dtype)
        out = F.conv1d(x_padded, weight.unsqueeze(1), bias, groups=x.shape[1]).squeeze(-1)
        conv_state.copy_(x_padded[:, :, -(weight.shape[1] - 1):])
        return F.silu(out).to(x.dtype) if self.activation == "silu" else out.to(x.dtype)
