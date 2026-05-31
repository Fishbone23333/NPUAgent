import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, input_tensor):
        return input_tensor * 0.5 * (1.0 + torch.erf(input_tensor * 0.7071067811865476))
