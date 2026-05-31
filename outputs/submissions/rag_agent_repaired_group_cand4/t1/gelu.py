import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, input_tensor):
        return torch.nn.functional.gelu(input_tensor, approximate="none")
