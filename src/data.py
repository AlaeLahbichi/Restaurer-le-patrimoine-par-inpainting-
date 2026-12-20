import glob
import os

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import Dataset

from src.masks import random_mask

EXTS = (".jpg", ".jpeg", ".png")


def list_images(data_dir):
    files = [f for f in glob.glob(os.path.join(data_dir, "**", "*"), recursive=True)
             if f.lower().endswith(EXTS)]
    return sorted(files)


def make_split(data_dir, csv_path, ratios=(0.70, 0.15, 0.15), seed=42):
    """70/15/15 split saved in a CSV so that every run uses the same images."""
    if os.path.exists(csv_path):
        return pd.read_csv(csv_path)
    files = list_images(data_dir)
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(files))
    n_tr = int(ratios[0] * len(files))
    n_va = int(ratios[1] * len(files))
    split = np.empty(len(files), dtype=object)
    split[idx[:n_tr]] = "train"
    split[idx[n_tr:n_tr + n_va]] = "val"
    split[idx[n_tr + n_va:]] = "test"
    df = pd.DataFrame({
        "path": [os.path.relpath(f, data_dir) for f in files],
        "label": ["zellige" if f"{os.sep}true{os.sep}" in f else "autre_motif" for f in files],
        "split": split,
    })
    os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
    df.to_csv(csv_path, index=False)
    return df


def load_image(path, size=128):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    s = min(w, h)
    img = img.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    return np.asarray(img.resize((size, size), Image.BICUBIC))


def load_split(df, data_dir, split, size=128):
    paths = df[df.split == split].path.tolist()
    return np.stack([load_image(os.path.join(data_dir, p), size) for p in paths])


class InpaintDataset(Dataset):
    """Images kept in RAM (uint8). Returns (image [-1,1], random mask)."""

    def __init__(self, images, augment=True, seed=0):
        self.images = images
        self.augment = augment
        self.seed = seed
        self.epoch = 0

    def __len__(self):
        return len(self.images)

    def __getitem__(self, i):
        img = self.images[i]
        rng = np.random.default_rng((self.seed, self.epoch, i))
        if self.augment:
            if rng.random() < 0.5:
                img = img[:, ::-1]
            if rng.random() < 0.5:
                img = img[::-1]
            img = np.rot90(img, rng.integers(0, 4))
        x = torch.from_numpy(np.ascontiguousarray(img)).permute(2, 0, 1).float() / 127.5 - 1
        m = torch.from_numpy(random_mask(img.shape[0], rng))[None]
        return x, m
