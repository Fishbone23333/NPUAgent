import torch
import torch.nn as nn


class ModelNew(nn.Module):
    def __init__(self, top_k=2):
        super(ModelNew, self).__init__()
        self.top_k = top_k

    def forward(self, gating_logits):
        shifted = gating_logits - gating_logits.max(dim=-1, keepdim=True).values
        probs = torch.exp(shifted)
        probs = probs / probs.sum(dim=-1, keepdim=True)
        values, indices = torch.topk(probs, self.top_k, dim=-1)
        return values / values.sum(dim=-1, keepdim=True), indices
