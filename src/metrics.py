import itertools

import lpips
import numpy as np
import torch
from skimage.metrics import structural_similarity

_LPIPS = {}


def get_lpips(device):
    if device.type not in _LPIPS:
        _LPIPS[device.type] = lpips.LPIPS(net="alex", verbose=False).to(device).eval()
    return _LPIPS[device.type]


def psnr(a, b, mask=None):
    """a, b uint8 HWC. With a mask, PSNR is computed on the hole only."""
    a, b = a.astype(np.float64), b.astype(np.float64)
    if mask is not None:
        mse = ((a - b) ** 2)[mask > 0.5].mean()
    else:
        mse = ((a - b) ** 2).mean()
    return 10 * np.log10(255 ** 2 / max(mse, 1e-10))


def ssim(a, b):
    return structural_similarity(a, b, channel_axis=2, data_range=255)


@torch.no_grad()
def lpips_batch(x, y, device):
    """x, y tensors in [-1,1] (B,3,H,W). Lower = perceptually closer."""
    return get_lpips(device)(x.to(device), y.to(device)).flatten().cpu().numpy()


@torch.no_grad()
def diversity(samples, device):
    """samples (n,B,3,H,W): mean pairwise LPIPS between the n proposals of each image."""
    n = samples.shape[0]
    scores = [lpips_batch(samples[i], samples[j], device) for i, j in itertools.combinations(range(n), 2)]
    return np.mean(scores, 0)
