import os
import random
import time

import numpy as np
import torch
import yaml


def load_config(path="configs/default.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)


def seed_everything(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def sync(device):
    if device.type == "cuda":
        torch.cuda.synchronize()
    elif device.type == "mps":
        torch.mps.synchronize()


def peak_memory_mb(device):
    if device.type == "cuda":
        return torch.cuda.max_memory_allocated() / 2**20
    if device.type == "mps":
        return torch.mps.driver_allocated_memory() / 2**20
    return float("nan")


def count_params(model):
    return sum(p.numel() for p in model.parameters())


def to_uint8(x):
    """Tensor [-1,1] (B,3,H,W) or (3,H,W) -> numpy uint8 HWC."""
    x = ((x.detach().float().cpu().clamp(-1, 1) + 1) * 127.5).round().byte()
    if x.dim() == 4:
        return x.permute(0, 2, 3, 1).numpy()
    return x.permute(1, 2, 0).numpy()


def to_tensor(img):
    """numpy uint8 HWC (or BHWC) -> tensor [-1,1]."""
    t = torch.from_numpy(np.ascontiguousarray(img)).float() / 127.5 - 1
    if t.dim() == 3:
        return t.permute(2, 0, 1)
    return t.permute(0, 3, 1, 2)


class Timer:
    def __enter__(self):
        self.t = time.perf_counter()
        return self

    def __exit__(self, *a):
        self.elapsed = time.perf_counter() - self.t


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path
