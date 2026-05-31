import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, combined):
        x = combined[..., :4096]
        y = combined[..., 4096:]
        return x * torch.sigmoid(x) * y
