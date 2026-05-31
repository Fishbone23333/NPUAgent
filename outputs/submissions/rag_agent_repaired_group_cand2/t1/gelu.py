import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, input_tensor):
        return 0.5 * input_tensor * (1.0 + torch.erf(input_tensor / 1.4142135623730951))
