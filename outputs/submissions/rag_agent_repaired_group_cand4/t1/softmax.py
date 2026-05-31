import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, dim=-1):
        super(ModelNew, self).__init__()
        self.dim = dim

    def forward(self, input_tensor):
        shifted = input_tensor - torch.max(input_tensor, dim=self.dim, keepdim=True).values
        numerator = torch.exp(shifted)
        denominator = torch.sum(numerator, dim=self.dim, keepdim=True)
        return numerator / denominator
