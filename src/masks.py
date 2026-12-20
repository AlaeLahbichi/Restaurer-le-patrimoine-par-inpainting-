import cv2
import numpy as np

MASK_TYPES = ("square", "irregular", "central")


def square_mask(size, ratio, rng):
    side = int(round(size * np.sqrt(ratio)))
    y, x = rng.integers(0, size - side + 1, size=2)
    m = np.zeros((size, size), np.float32)
    m[y:y + side, x:x + side] = 1
    return m


def central_mask(size, ratio, rng=None):
    side = int(round(size * np.sqrt(ratio)))
    o = (size - side) // 2
    m = np.zeros((size, size), np.float32)
    m[o:o + side, o:o + side] = 1
    return m


def irregular_mask(size, ratio, rng):
    """Random brush strokes until the covered area reaches the target ratio."""
    m = np.zeros((size, size), np.uint8)
    width = max(4, size // 12)
    while m.mean() < ratio:
        x, y = rng.integers(0, size, size=2)
        for _ in range(rng.integers(3, 8)):
            angle = rng.uniform(0, 2 * np.pi)
            length = rng.integers(size // 10, size // 4)
            nx = int(np.clip(x + length * np.cos(angle), 0, size - 1))
            ny = int(np.clip(y + length * np.sin(angle), 0, size - 1))
            cv2.line(m, (int(x), int(y)), (nx, ny), 1, int(width))
            x, y = nx, ny
            if m.mean() >= ratio:
                break
    return m.astype(np.float32)


def make_mask(kind, ratio, size=128, rng=None):
    rng = rng if rng is not None else np.random.default_rng()
    if kind == "square":
        return square_mask(size, ratio, rng)
    if kind == "central":
        return central_mask(size, ratio, rng)
    if kind == "irregular":
        return irregular_mask(size, ratio, rng)
    raise ValueError(kind)


def random_mask(size, rng, ratios=(0.05, 0.45)):
    """Training mask: random type and random coverage."""
    kind = MASK_TYPES[rng.integers(0, 3)]
    return make_mask(kind, rng.uniform(*ratios), size, rng)


def apply_mask(img, mask, fill=0.0):
    """img tensor [-1,1] (..,3,H,W), mask (..,1,H,W) with 1 = missing."""
    return img * (1 - mask) + fill * mask
