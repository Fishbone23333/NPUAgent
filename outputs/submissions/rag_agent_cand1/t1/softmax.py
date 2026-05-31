import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, dim=-1):
        super(ModelNew, self).__init__()
        self.dim = dim

    def forward(self, input_tensor):
        return torch.softmax(input_tensor, dim=self.dim)
