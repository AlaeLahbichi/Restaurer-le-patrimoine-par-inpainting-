import torch
import torch.nn as nn
import torch.nn.functional as F


class GatedMaskedConv(nn.Module):
    """Gated PixelCNN layer (vertical + horizontal stacks, no blind spot)
    with a spatial conditioning map added inside the gates."""

    def __init__(self, mask_type, dim, cond_dim, kernel=3, residual=True):
        super().__init__()
        self.mask_type, self.residual = mask_type, residual
        self.vert = nn.Conv2d(dim, 2 * dim, (kernel // 2 + 1, kernel), 1, (kernel // 2, kernel // 2))
        self.v2h = nn.Conv2d(2 * dim, 2 * dim, 1)
        self.horiz = nn.Conv2d(dim, 2 * dim, (1, kernel // 2 + 1), 1, (0, kernel // 2))
        self.h_res = nn.Conv2d(dim, dim, 1)
        self.cond = nn.Conv2d(cond_dim, 2 * dim, 1)

    @staticmethod
    def gate(x):
        a, b = x.chunk(2, 1)
        return torch.tanh(a) * torch.sigmoid(b)

    def forward(self, xv, xh, c):
        if self.mask_type == "A":
            self.vert.weight.data[:, :, -1].zero_()
            self.horiz.weight.data[:, :, :, -1].zero_()
        H, W = xv.shape[-2:]
        c = self.cond(c)
        hv = self.vert(xv)[:, :, :H, :]
        out_v = self.gate(hv + c)
        hh = self.horiz(xh)[:, :, :, :W]
        out = self.gate(self.v2h(hv) + hh + c)
        out_h = self.h_res(out) + (xh if self.residual else 0)
        return out_v, out_h


class CondNet(nn.Module):
    """Non-causal network that reads the known codes (+ a MASK token) and the mask.
    It gives every position a global view of the surrounding motif."""

    def __init__(self, K, dim, dilations=(1, 2, 4, 8, 1, 2, 4, 8)):
        super().__init__()
        self.embed = nn.Embedding(K + 1, dim)
        self.inp = nn.Conv2d(dim + 1, dim, 3, padding=1)
        self.blocks = nn.ModuleList([
            nn.Sequential(nn.GELU(), nn.Conv2d(dim, dim, 3, padding=d, dilation=d),
                          nn.GELU(), nn.Conv2d(dim, dim, 1)) for d in dilations])

    def forward(self, tokens, code_mask):
        x = self.embed(tokens).permute(0, 3, 1, 2)
        x = self.inp(torch.cat([x, code_mask[:, None].float()], 1))
        for b in self.blocks:
            x = x + b(x)
        return x


class ConditionalPixelCNN(nn.Module):
    def __init__(self, K=512, channels=128, layers=12, cond_channels=128):
        super().__init__()
        self.K = K
        self.embed = nn.Embedding(K, channels)
        self.cond_net = CondNet(K, cond_channels)
        self.layers = nn.ModuleList([
            GatedMaskedConv("A" if i == 0 else "B", channels, cond_channels, 7 if i == 0 else 3, residual=i > 0)
            for i in range(layers)])
        self.out = nn.Sequential(nn.Conv2d(channels, 512, 1), nn.ReLU(), nn.Conv2d(512, K, 1))

    def forward(self, x, cond_feats):
        h = self.embed(x).permute(0, 3, 1, 2)
        xv, xh = h, h
        for layer in self.layers:
            xv, xh = layer(xv, xh, cond_feats)
        return self.out(xh)

    @torch.no_grad()
    def sample(self, x, cond_tokens, code_mask, temperature=1.0, top_k=None):
        """Fill the unknown codes one by one in raster order. Known codes stay fixed."""
        x = x.clone()
        cond = self.cond_net(cond_tokens, code_mask)
        positions = code_mask.any(0).nonzero().tolist()
        for i, j in positions:
            logits = self.forward(x[:, :i + 1], cond[:, :, :i + 1])[:, :, i, j] / temperature
            if top_k:
                v, _ = logits.topk(top_k, 1)
                logits[logits < v[:, -1:]] = -float("inf")
            s = torch.multinomial(F.softmax(logits, 1), 1)[:, 0]
            x[:, i, j] = torch.where(code_mask[:, i, j], s, x[:, i, j])
        return x
