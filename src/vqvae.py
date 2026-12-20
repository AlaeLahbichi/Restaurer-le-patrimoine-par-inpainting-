import torch
import torch.nn as nn
import torch.nn.functional as F


class ResBlock(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.block = nn.Sequential(
            nn.ReLU(), nn.Conv2d(c, c, 3, padding=1),
            nn.ReLU(), nn.Conv2d(c, c, 1))

    def forward(self, x):
        return x + self.block(x)


class VectorQuantizerEMA(nn.Module):
    """Codebook updated with exponential moving averages + restart of dead codes."""

    def __init__(self, K, D, beta=0.25, decay=0.99, eps=1e-5):
        super().__init__()
        self.K, self.D, self.beta, self.decay, self.eps = K, D, beta, decay, eps
        embed = torch.randn(K, D) * 0.1
        self.register_buffer("embed", embed)
        self.register_buffer("embed_avg", embed.clone())
        self.register_buffer("cluster_size", torch.ones(K))

    def codes(self, flat):
        d = flat.pow(2).sum(1, keepdim=True) - 2 * flat @ self.embed.t() + self.embed.pow(2).sum(1)
        return d.argmin(1)

    def forward(self, z):
        B, D, H, W = z.shape
        flat = z.permute(0, 2, 3, 1).reshape(-1, D)
        idx = self.codes(flat)
        q = self.embed[idx].view(B, H, W, D).permute(0, 3, 1, 2)

        if self.training:
            with torch.no_grad():
                onehot = F.one_hot(idx, self.K).type(flat.dtype)
                self.cluster_size.mul_(self.decay).add_(onehot.sum(0), alpha=1 - self.decay)
                self.embed_avg.mul_(self.decay).add_(onehot.t() @ flat, alpha=1 - self.decay)
                n = self.cluster_size.sum()
                size = (self.cluster_size + self.eps) / (n + self.K * self.eps) * n
                self.embed.copy_(self.embed_avg / size[:, None])
                dead = self.cluster_size < 1e-2
                if dead.any():
                    r = flat[torch.randint(0, flat.shape[0], (int(dead.sum()),), device=flat.device)]
                    self.embed[dead] = r
                    self.embed_avg[dead] = r
                    self.cluster_size[dead] = 1.0

        loss = self.beta * F.mse_loss(z, q.detach())
        q = z + (q - z).detach()
        probs = torch.bincount(idx, minlength=self.K).float() / idx.numel()
        perplexity = torch.exp(-(probs * torch.log(probs + 1e-10)).sum())
        return q, loss, idx.view(B, H, W), perplexity


class VQVAE(nn.Module):
    """128x128 image -> 32x32 grid of discrete codes (codebook of K vectors)."""

    def __init__(self, hidden=128, res_blocks=2, embed_dim=64, codebook_size=512, beta=0.25, ema_decay=0.99):
        super().__init__()
        h = hidden
        self.encoder = nn.Sequential(
            nn.Conv2d(3, h // 2, 4, 2, 1), nn.ReLU(),
            nn.Conv2d(h // 2, h, 4, 2, 1), nn.ReLU(),
            nn.Conv2d(h, h, 3, 1, 1),
            *[ResBlock(h) for _ in range(res_blocks)], nn.ReLU(),
            nn.Conv2d(h, embed_dim, 1))
        self.vq = VectorQuantizerEMA(codebook_size, embed_dim, beta, ema_decay)
        self.decoder = nn.Sequential(
            nn.Conv2d(embed_dim, h, 3, 1, 1),
            *[ResBlock(h) for _ in range(res_blocks)], nn.ReLU(),
            nn.ConvTranspose2d(h, h // 2, 4, 2, 1), nn.ReLU(),
            nn.ConvTranspose2d(h // 2, 3, 4, 2, 1))
        self.K = codebook_size

    def forward(self, x):
        q, vq_loss, idx, ppl = self.vq(self.encoder(x))
        return self.decoder(q), vq_loss, idx, ppl

    @torch.no_grad()
    def encode(self, x):
        z = self.encoder(x)
        B, D, H, W = z.shape
        return self.vq.codes(z.permute(0, 2, 3, 1).reshape(-1, D)).view(B, H, W)

    @torch.no_grad()
    def decode(self, idx):
        q = self.vq.embed[idx].permute(0, 3, 1, 2)
        return self.decoder(q).clamp(-1, 1)
