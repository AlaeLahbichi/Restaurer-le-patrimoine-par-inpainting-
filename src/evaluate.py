import argparse
import os
import time

import numpy as np
import pandas as pd
import torch

from src.data import load_split, make_split
from src.inpaint import LABELS, METHODS, Inpainter
from src.masks import make_mask
from src.metrics import diversity, lpips_batch, psnr, ssim
from src.utils import (count_params, ensure_dir, get_device, load_config, peak_memory_mb,
                       seed_everything, sync, to_uint8)


def fixed_masks(n, kind, ratio, size, seed=0):
    """Same masks for every method: seeded by (image, type, ratio)."""
    k = ("square", "irregular", "central").index(kind)
    return np.stack([make_mask(kind, ratio, size, np.random.default_rng((seed, i, k, int(ratio * 100))))
                     for i in range(n)])


def evaluate(cfg, device, inp, test_imgs, batch=64, log=print):
    n = min(cfg["eval"]["n_images"], len(test_imgs))
    imgs = test_imgs[:n]
    rows, div_rows = [], []
    for kind in cfg["masks"]["types"]:
        for ratio in cfg["masks"]["ratios"]:
            masks = fixed_masks(n, kind, ratio, cfg["image_size"], cfg["seed"])
            for s in range(0, n, batch):
                x = torch.from_numpy(imgs[s:s + batch]).permute(0, 3, 1, 2).float().div(127.5).sub(1).to(device)
                m = torch.from_numpy(masks[s:s + batch])[:, None].to(device)
                for method in METHODS:
                    sync(device); t = time.perf_counter()
                    out = inp.run(method, x, m, 1)[0]
                    sync(device); dt = (time.perf_counter() - t) / len(x)
                    lp = lpips_batch(out, x, device)
                    o8, x8 = to_uint8(out), imgs[s:s + batch]
                    for b in range(len(x)):
                        rows.append({"image": s + b, "method": method, "mask": kind, "ratio": ratio,
                                     "psnr": psnr(o8[b], x8[b]), "psnr_hole": psnr(o8[b], x8[b], masks[s + b]),
                                     "ssim": ssim(o8[b], x8[b]), "lpips": float(lp[b]), "seconds": dt})
            nd = cfg["eval"]["diversity_images"]
            x = torch.from_numpy(imgs[:nd]).permute(0, 3, 1, 2).float().div(127.5).sub(1).to(device)
            m = torch.from_numpy(masks[:nd])[:, None].to(device)
            for method in ("gan", "vqvae_pixelcnn"):
                samples = inp.run(method, x, m, cfg["eval"]["n_proposals"])
                div_rows.append({"method": method, "mask": kind, "ratio": ratio,
                                 "diversity_lpips": float(diversity(samples, device).mean())})
            div_rows.append({"method": "opencv", "mask": kind, "ratio": ratio, "diversity_lpips": 0.0})
            log(f"[eval] {kind} {int(ratio * 100)}% done")
    per_image = pd.DataFrame(rows)
    div = pd.DataFrame(div_rows)
    agg = (per_image.groupby(["method", "mask", "ratio"])[["psnr", "psnr_hole", "ssim", "lpips", "seconds"]]
           .mean().reset_index().merge(div, on=["method", "mask", "ratio"]))
    return per_image, agg


def select_temperature(cfg, device, inp, val_imgs, temps=(0.5, 0.6, 0.7, 0.8, 0.9, 1.0), n=48, log=print):
    """Sampling temperature chosen on the validation set (lowest LPIPS). Also measures diversity."""
    rows = []
    masks = np.concatenate([fixed_masks(n // 2, k, 0.2, cfg["image_size"], cfg["seed"] + 7) for k in ("square", "irregular")])
    imgs = np.concatenate([val_imgs[:n // 2]] * 2)
    x = torch.from_numpy(imgs).permute(0, 3, 1, 2).float().div(127.5).sub(1).to(device)
    m = torch.from_numpy(masks)[:, None].to(device)
    for t in temps:
        torch.manual_seed(cfg["seed"])
        s = inp.vq(x, m, 2, temperature=t)
        rows.append({"temperature": t, "lpips": float(lpips_batch(s[0], x, device).mean()),
                     "diversity_lpips": float(diversity(s, device).mean())})
        log(f"[temp] T={t} lpips={rows[-1]['lpips']:.4f} div={rows[-1]['diversity_lpips']:.4f}")
    df = pd.DataFrame(rows)
    best = float(df.loc[df.lpips.idxmin(), "temperature"])
    cfg["pixelcnn"]["temperature"] = best
    return df, best


def efficiency(cfg, device, inp, test_imgs, n=16):
    """Time per image (batch of 1) and memory, on 20% square masks."""
    rows = []
    masks = fixed_masks(n, "square", 0.2, cfg["image_size"], cfg["seed"])
    params = {"opencv": 0, "gan": count_params(inp.gen),
              "vqvae_pixelcnn": count_params(inp.vqvae) + count_params(inp.pixelcnn)}
    for method in METHODS:
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        times = []
        for i in range(n):
            x = torch.from_numpy(test_imgs[i:i + 1]).permute(0, 3, 1, 2).float().div(127.5).sub(1).to(device)
            m = torch.from_numpy(masks[i:i + 1])[:, None].to(device)
            sync(device); t = time.perf_counter()
            inp.run(method, x, m, 4)
            sync(device); times.append(time.perf_counter() - t)
        rows.append({"method": method, "params_M": params[method] / 1e6,
                     "seconds_4_proposals": float(np.median(times[1:])),
                     "memory_MB": peak_memory_mb(device) if method != "opencv" else 0.0})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--reuse-temperature", action="store_true",
                    help="reprend la température de results/temperature.csv au lieu de la recalculer")
    a = ap.parse_args()
    cfg = load_config(a.config)
    seed_everything(cfg["seed"])
    device = get_device()
    df = make_split(cfg["data_dir"], cfg["split_csv"], tuple(cfg["split"].values()), cfg["seed"])
    test = load_split(df, cfg["data_dir"], "test", cfg["image_size"])
    val = load_split(df, cfg["data_dir"], "val", cfg["image_size"])
    inp = Inpainter(cfg, device)
    out = ensure_dir(cfg["results_dir"])
    tpath = os.path.join(out, "temperature.csv")
    if a.reuse_temperature and os.path.exists(tpath):
        temp_df = pd.read_csv(tpath)
        best = float(temp_df.loc[temp_df.lpips.idxmin(), "temperature"])
        cfg["pixelcnn"]["temperature"] = best
    else:
        temp_df, best = select_temperature(cfg, device, inp, val)
        temp_df.to_csv(tpath, index=False)
    print("température retenue :", best)
    per_image, agg = evaluate(cfg, device, inp, test)
    per_image.to_csv(os.path.join(out, "metrics_per_image.csv"), index=False)
    agg.to_csv(os.path.join(out, "metrics.csv"), index=False)
    eff = efficiency(cfg, device, inp, test)
    eff.to_csv(os.path.join(out, "efficiency.csv"), index=False)
    summary = agg.groupby(["method", "ratio"])[["psnr_hole", "ssim", "lpips", "diversity_lpips"]].mean().round(4)
    print(summary)
    print(eff)
    from src.figures import make_all_figures
    make_all_figures(cfg, device, inp, test, per_image, agg)


if __name__ == "__main__":
    main()
