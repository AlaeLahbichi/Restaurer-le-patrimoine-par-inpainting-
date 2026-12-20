import os

import numpy as np
import torch
import torch.nn.functional as F

from src.baseline import opencv_inpaint
from src.gan import Generator
from src.pixelcnn import ConditionalPixelCNN
from src.utils import to_tensor, to_uint8
from src.vqvae import VQVAE

METHODS = ("opencv", "gan", "vqvae_pixelcnn")
LABELS = {"opencv": "OpenCV (Telea)", "gan": "GAN", "vqvae_pixelcnn": "VQ-VAE + PixelCNN"}


def code_mask_from_pixels(mask, down=4, dilation=1):
    """Pixel mask (B,1,H,W) -> mask on the code grid (B,h,w), dilated to drop codes touched by the hole."""
    cm = F.max_pool2d(mask, down)
    if dilation:
        cm = F.max_pool2d(cm, 2 * dilation + 1, 1, dilation)
    return cm[:, 0] > 0.5


def pixelcnn_inputs(vqvae, damaged, mask, dilation=1):
    codes = vqvae.encode(damaged)
    cm = code_mask_from_pixels(mask, 4, dilation)
    cond_tokens = codes.masked_fill(cm, vqvae.K)
    return codes, cm, cond_tokens


class Inpainter:
    def __init__(self, cfg, device, ckpt_dir=None):
        self.cfg, self.device = cfg, device
        ckpt_dir = ckpt_dir or cfg["ckpt_dir"]
        v, p, g = cfg["vqvae"], cfg["pixelcnn"], cfg["gan"]
        self.vqvae = VQVAE(v["hidden"], v["res_blocks"], v["embed_dim"], v["codebook_size"]).to(device).eval()
        self.pixelcnn = ConditionalPixelCNN(v["codebook_size"], p["channels"], p["layers"], p["cond_channels"]).to(device).eval()
        self.gen = Generator(g["base"]).to(device).eval()
        for name, model in (("vqvae", self.vqvae), ("pixelcnn", self.pixelcnn), ("gan_G", self.gen)):
            path = os.path.join(ckpt_dir, f"{name}.pt")
            if os.path.exists(path):
                model.load_state_dict(torch.load(path, map_location=device))
            else:
                print(f"[warn] missing checkpoint {path}")

    @torch.no_grad()
    def gan(self, x, m, n=1):
        """x (B,3,H,W) in [-1,1], m (B,1,H,W). Returns (n,B,3,H,W)."""
        outs = []
        for _ in range(n):
            y = self.gen(x * (1 - m), m)
            outs.append(y * m + x * (1 - m))
        return torch.stack(outs)

    @torch.no_grad()
    def vq(self, x, m, n=1, temperature=None, top_k=None):
        temperature = temperature or self.cfg["pixelcnn"]["temperature"]
        damaged = x * (1 - m)
        codes, cm, cond = pixelcnn_inputs(self.vqvae, damaged, m, self.cfg["pixelcnn"]["code_dilation"])
        B = x.shape[0]
        rep = lambda t: t.repeat(n, *[1] * (t.dim() - 1))
        sampled = self.pixelcnn.sample(rep(codes.masked_fill(cm, 0)), rep(cond), rep(cm), temperature, top_k)
        dec = self.vqvae.decode(sampled)
        out = dec * rep(m) + rep(x) * (1 - rep(m))
        return out.view(n, B, *x.shape[1:])

    def opencv(self, x, m):
        imgs, masks = to_uint8(x), m[:, 0].cpu().numpy()
        out = np.stack([opencv_inpaint(i, k) for i, k in zip(imgs, masks)])
        return to_tensor(out).to(x.device)[None]

    def run(self, method, x, m, n=1):
        if method == "opencv":
            return self.opencv(x, m).repeat(n, 1, 1, 1, 1)
        if method == "gan":
            return self.gan(x, m, n)
        return self.vq(x, m, n)

    def propose(self, img_u8, mask, method="vqvae_pixelcnn", n=4):
        """Demo helper: numpy image + numpy mask -> list of n numpy images."""
        x = to_tensor(img_u8)[None].to(self.device)
        m = torch.from_numpy(mask.astype(np.float32))[None, None].to(self.device)
        out = self.run(method, x, m, n)[:, 0]
        return list(to_uint8(out))
