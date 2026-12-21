import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

from src.evaluate import fixed_masks
from src.inpaint import LABELS, METHODS
from src.masks import make_mask
from src.utils import ensure_dir, to_uint8

COLORS = {"opencv": "#257de0", "gan": "#f47230", "vqvae_pixelcnn": "#00b894"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
MASK_FR = {"square": "carré", "irregular": "irrégulier", "central": "central"}

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TEXT2, "xtick.color": TEXT2,
    "ytick.color": TEXT2, "text.color": TEXT, "axes.titleweight": "bold", "axes.titlesize": 11,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "legend.frameon": False, "savefig.dpi": 160, "savefig.bbox": "tight"})


def _show_masked(img, mask):
    out = img.copy()
    out[mask > 0.5] = (236, 236, 236)
    return out


def _tensor(imgs, masks, device):
    x = torch.from_numpy(imgs).permute(0, 3, 1, 2).float().div(127.5).sub(1).to(device)
    m = torch.from_numpy(masks)[:, None].float().to(device)
    return x, m


def fig_masks(img, path, size=128):
    fig, axes = plt.subplots(3, 3, figsize=(6.4, 6.6))
    for r, kind in enumerate(("square", "irregular", "central")):
        for c, ratio in enumerate((0.1, 0.2, 0.4)):
            m = make_mask(kind, ratio, size, np.random.default_rng(r * 10 + c))
            ax = axes[r, c]
            ax.imshow(_show_masked(img, m)); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
            if r == 0:
                ax.set_title(f"{int(ratio * 100)} %")
            if c == 0:
                ax.set_ylabel(MASK_FR[kind], fontsize=11, color=TEXT)
    fig.suptitle("Masques générés automatiquement (zone grise = partie manquante)", fontsize=11)
    fig.savefig(path); plt.close(fig)


def fig_comparison(inp, imgs, cfg, device, path, idx=(3, 17, 51)):
    rows = [("square", 0.1), ("irregular", 0.2), ("central", 0.4)]
    sel = list(zip(idx, rows))
    fig, axes = plt.subplots(len(sel), 5, figsize=(9, 1.95 * len(sel)))
    for r, (i, (kind, ratio)) in enumerate(sel):
        m = fixed_masks(i + 1, kind, ratio, cfg["image_size"], cfg["seed"])[i:i + 1]
        x, mt = _tensor(imgs[i:i + 1], m, device)
        outs = [to_uint8(inp.run(meth, x, mt, 1)[0])[0] for meth in METHODS]
        panels = [imgs[i], _show_masked(imgs[i], m[0])] + outs
        titles = ["Original", f"Masque {MASK_FR[kind]} {int(ratio * 100)} %"] + [LABELS[k] for k in METHODS]
        for c, (p, t) in enumerate(zip(panels, titles)):
            ax = axes[r, c]; ax.imshow(p); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
            ax.set_title(t, fontsize=9, fontweight="bold" if c >= 2 else "normal",
                         color=COLORS.get(METHODS[c - 2], TEXT) if c >= 2 else TEXT)
    fig.savefig(path); plt.close(fig)


def fig_proposals(inp, imgs, cfg, device, path, idx=(5, 29), kind="square", ratio=0.2):
    n = cfg["eval"]["n_proposals"]
    fig, axes = plt.subplots(2 * len(idx), n + 1, figsize=(1.9 * (n + 1), 2.0 * 2 * len(idx)))
    for k, i in enumerate(idx):
        m = fixed_masks(i + 1, kind, ratio, cfg["image_size"], cfg["seed"])[i:i + 1]
        x, mt = _tensor(imgs[i:i + 1], m, device)
        for j, meth in enumerate(("gan", "vqvae_pixelcnn")):
            r = 2 * k + j
            props = to_uint8(inp.run(meth, x, mt, n)[:, 0])
            axes[r, 0].imshow(_show_masked(imgs[i], m[0]))
            axes[r, 0].set_ylabel(LABELS[meth], color=COLORS[meth], fontweight="bold", fontsize=9)
            for c in range(n):
                axes[r, c + 1].imshow(props[c])
                if r == 0:
                    axes[r, c + 1].set_title(f"Proposition {c + 1}", fontsize=9)
            for ax in axes[r]:
                ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    axes[0, 0].set_title("Entrée", fontsize=9)
    fig.suptitle("Quatre propositions par image : le GAN répète, VQ-VAE + PixelCNN varie", fontsize=11)
    fig.savefig(path); plt.close(fig)


def fig_metrics_vs_ratio(agg, path):
    s = agg.groupby(["method", "ratio"])[["psnr_hole", "ssim", "lpips"]].mean().reset_index()
    specs = [("psnr_hole", "PSNR dans le trou (dB) ↑"), ("ssim", "SSIM image entière ↑"), ("lpips", "LPIPS ↓")]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
    for ax, (col, title) in zip(axes, specs):
        for meth in METHODS:
            d = s[s.method == meth]
            ax.plot(d.ratio * 100, d[col], color=COLORS[meth], lw=2, marker="o", ms=7,
                    markeredgecolor="white", markeredgewidth=2, label=LABELS[meth])
        ax.set_title(title); ax.set_xlabel("taille de la zone manquante (%)"); ax.set_xticks([10, 20, 40])
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, fontsize=9.5, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(path); plt.close(fig)


def fig_diversity(agg, path):
    s = agg.groupby(["method", "ratio"]).diversity_lpips.mean().unstack()
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    w = 0.26
    for k, meth in enumerate(METHODS):
        xs = np.arange(len(s.columns)) + (k - 1) * w
        ax.bar(xs, s.loc[meth].values, w - 0.02, color=COLORS[meth], label=LABELS[meth])
        for xx, v in zip(xs, s.loc[meth].values):
            ax.text(xx, v + 0.003, f"{v:.3f}", ha="center", fontsize=7.5, color=TEXT2)
    ax.set_xticks(np.arange(len(s.columns))); ax.set_xticklabels([f"{int(r * 100)} %" for r in s.columns])
    ax.set_ylabel("LPIPS moyen entre propositions"); ax.set_title("Diversité des 4 propositions ↑")
    ax.legend(fontsize=8.5); ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_training(cfg, path):
    logs = os.path.join(cfg["results_dir"], "logs")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
    specs = [("vqvae", "val_mse", "VQ-VAE : MSE de reconstruction (val)", "#257de0"),
             ("pixelcnn", "val_acc", "PixelCNN : précision des codes masqués (val)", "#00b894"),
             ("gan", "val_hole_l1", "GAN : L1 dans le trou (val)", "#f47230")]
    for ax, (name, col, title, color) in zip(axes, specs):
        f = os.path.join(logs, f"{name}.csv")
        if os.path.exists(f):
            d = pd.read_csv(f)
            ax.plot(d.epoch, d[col], color=color, lw=2)
        ax.set_title(title, fontsize=10); ax.set_xlabel("époque")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_vqvae_recon(inp, imgs, device, path, n=6):
    x = torch.from_numpy(imgs[:n]).permute(0, 3, 1, 2).float().div(127.5).sub(1).to(device)
    with torch.no_grad():
        rec = to_uint8(inp.vqvae.decode(inp.vqvae.encode(x)))
    fig, axes = plt.subplots(2, n, figsize=(1.6 * n, 3.4))
    for c in range(n):
        axes[0, c].imshow(imgs[c]); axes[1, c].imshow(rec[c])
        for ax in axes[:, c]:
            ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    axes[0, 0].set_ylabel("Original"); axes[1, 0].set_ylabel("VQ-VAE")
    fig.suptitle("Reconstruction VQ-VAE : 128×128 → grille 32×32 de codes → 128×128", fontsize=10)
    fig.savefig(path); plt.close(fig)


def fig_failures(inp, imgs, per_image, cfg, device, path, k=4):
    d = per_image[(per_image.method == "vqvae_pixelcnn") & (per_image.ratio == 0.4)].nlargest(k, "lpips")
    fig, axes = plt.subplots(k, 3, figsize=(5.6, 1.9 * k))
    for r, (_, row) in enumerate(d.iterrows()):
        i = int(row.image)
        m = fixed_masks(i + 1, row["mask"], row.ratio, cfg["image_size"], cfg["seed"])[i:i + 1]
        x, mt = _tensor(imgs[i:i + 1], m, device)
        out = to_uint8(inp.run("vqvae_pixelcnn", x, mt, 1)[0])[0]
        for c, (p, t) in enumerate(zip([imgs[i], _show_masked(imgs[i], m[0]), out],
                                       ["Original", f"Masque {MASK_FR[row['mask']]} 40 %", f"LPIPS {row.lpips:.2f}"])):
            axes[r, c].imshow(p); axes[r, c].set_title(t, fontsize=9)
            axes[r, c].set_xticks([]); axes[r, c].set_yticks([]); axes[r, c].grid(False)
    fig.suptitle("Cas d'échec (pires LPIPS, VQ-VAE + PixelCNN)", fontsize=10)
    fig.savefig(path); plt.close(fig)


def fig_temperature(temp_df, best, path):
    fig, ax = plt.subplots(figsize=(5.4, 3.4))
    c = COLORS["vqvae_pixelcnn"]
    ax.plot(temp_df.diversity_lpips, temp_df.lpips, color=c, lw=2, marker="o", ms=8,
            markeredgecolor="white", markeredgewidth=2)
    for _, r in temp_df.iterrows():
        bold = abs(r.temperature - best) < 1e-9
        ax.annotate(f"T = {r.temperature:.1f}" + (" (retenue)" if bold else ""), (r.diversity_lpips, r.lpips),
                    textcoords="offset points", xytext=(7, 4), fontsize=8.5, color=TEXT if bold else TEXT2,
                    fontweight="bold" if bold else "normal")
    ax.set_xlabel("diversité entre propositions (LPIPS) →")
    ax.set_ylabel("← erreur perceptuelle (LPIPS)")
    ax.set_title("Température du PixelCNN : qualité vs diversité (validation)")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def make_all_figures(cfg, device, inp, test_imgs, per_image, agg):
    out = ensure_dir(os.path.join(cfg["results_dir"], "figures"))
    tpath = os.path.join(cfg["results_dir"], "temperature.csv")
    if os.path.exists(tpath):
        fig_temperature(pd.read_csv(tpath), cfg["pixelcnn"]["temperature"], os.path.join(out, "temperature.png"))
    fig_masks(test_imgs[3], os.path.join(out, "masques.png"))
    fig_comparison(inp, test_imgs, cfg, device, os.path.join(out, "comparaison.png"))
    fig_proposals(inp, test_imgs, cfg, device, os.path.join(out, "propositions.png"))
    fig_metrics_vs_ratio(agg, os.path.join(out, "metriques_vs_taille.png"))
    fig_diversity(agg, os.path.join(out, "diversite.png"))
    fig_training(cfg, os.path.join(out, "entrainement.png"))
    fig_vqvae_recon(inp, test_imgs, device, os.path.join(out, "vqvae_reconstruction.png"))
    fig_failures(inp, test_imgs, per_image, cfg, device, os.path.join(out, "echecs.png"))
    table = agg.groupby(["method", "ratio"])[["psnr_hole", "ssim", "lpips", "diversity_lpips"]].mean().round(3)
    lines = ["| Méthode | Zone | PSNR trou (dB) | SSIM | LPIPS | Diversité |", "|---|---|---|---|---|---|"]
    for (meth, ratio), r in table.iterrows():
        lines.append(f"| {LABELS[meth]} | {int(ratio * 100)} % | {r.psnr_hole:.2f} | {r.ssim:.3f} | {r.lpips:.3f} | {r.diversity_lpips:.3f} |")
    with open(os.path.join(cfg["results_dir"], "metrics_table.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
