import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, dim=-1):
        super(ModelNew, self).__init__()
        self.dim = dim

    def forward(self, input_tensor):
        shifted = input_tensor - input_tensor.max(dim=self.dim, keepdim=True).values
        exp_value = torch.exp(shifted)
        return exp_value / exp_value.sum(dim=self.dim, keepdim=True)
