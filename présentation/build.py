"""Prépare la présentation web : copie les figures, crée les visuels et écrit data.js à partir de results/.
Usage : python présentation/build.py"""
import json
import os
import shutil
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "report"))
from summary import METHODS, load  # noqa: E402
from report_text import SLIDE_VISUAL, TAKEAWAYS  # noqa: E402

ASSETS = os.path.join(HERE, "assets")
FIGS = ["masques", "comparaison", "propositions", "metriques_vs_taille", "diversite", "temperature",
        "echecs", "entrainement", "vqvae_reconstruction"]


def dataset_strip(path, n=10, size=160):
    data_dir = os.path.join(ROOT, "data", "raw", "moroccan-zellige")
    df = pd.read_csv(os.path.join(ROOT, "data", "split.csv"))
    picks = list(df[df.label == "zellige"].sample(7, random_state=1).path) + \
        list(df[df.label == "autre_motif"].sample(3, random_state=1).path)
    np.random.default_rng(3).shuffle(picks)
    strip = Image.new("RGB", (n * size + (n - 1) * 8, size), "white")
    for i, p in enumerate(picks[:n]):
        strip.paste(Image.open(os.path.join(data_dir, p)).convert("RGB").resize((size, size)), (i * (size + 8), 0))
    strip.save(path, quality=92)


def zellige_deco(path, n=6):
    """Motif d'étoiles à 8 branches (décor du pptx)."""
    cols = ["#0f8a64", "#1d4e89", "#d9a441", "#f3efe6", "#c2553a"]
    fig, ax = plt.subplots(figsize=(6, 6), dpi=200)
    ax.set_xlim(0, n); ax.set_ylim(0, n); ax.axis("off"); ax.set_aspect("equal")
    fig.patch.set_alpha(0)
    for i in range(n + 1):
        for j in range(n + 1):
            pts = [(i + (0.46 if k % 2 == 0 else 0.26) * np.cos(k * np.pi / 8 + np.pi / 16),
                    j + (0.46 if k % 2 == 0 else 0.26) * np.sin(k * np.pi / 8 + np.pi / 16)) for k in range(16)]
            ax.add_patch(Polygon(pts, closed=True, fc=cols[(i * 2 + j) % len(cols)], ec="#0a1020", lw=1.5))
            sq = [(i + .5 + .17 * np.cos(a), j + .5 + .17 * np.sin(a)) for a in np.arange(4) * np.pi / 2 + np.pi / 4]
            ax.add_patch(Polygon(sq, closed=True, fc=cols[(i + j + 2) % len(cols)], ec="#0a1020", lw=1.5))
    fig.savefig(path, transparent=True, bbox_inches="tight", pad_inches=0)
    plt.close(fig)


def main():
    os.makedirs(ASSETS, exist_ok=True)
    for f in FIGS:
        shutil.copy(os.path.join(ROOT, "results", "figures", f"{f}.png"), os.path.join(ASSETS, f"{f}.png"))
    for f in ("logo_emsi.png", "logo_honoris.png"):
        shutil.copy(os.path.join(ROOT, "report", "assets", f), os.path.join(ASSETS, f))
    dataset_strip(os.path.join(ASSETS, "dataset_strip.jpg"))
    zellige_deco(os.path.join(ASSETS, "zellige_deco.png"))

    S = load()
    br = S["by_ratio"]
    metrics = [{"method": m, "ratio": float(r), **{k: float(br.loc[(m, r), k]) for k in ("psnr_hole", "ssim", "lpips", "diversity_lpips")}}
               for r in S["ratios"] for m in METHODS]
    data = {
        "split": {k: int(v) for k, v in S["split"].items()}, "n_eval": S["n_eval"],
        "temperature": S["best_t"], "perplexity": S["vq_ppl"],
        "params": S["params"], "train_minutes": S["train_minutes"], "pixelcnn_acc": S["pc_acc"],
        "diversity": {m: float(S["overall"].loc[m, "diversity_lpips"]) for m in METHODS},
        "ratios": [float(r) for r in S["ratios"]], "metrics": metrics,
        "efficiency": S["eff"].to_dict(orient="records"),
        "text": {"visual": SLIDE_VISUAL, "size": S["text"]["size"], "temp": S["text"]["temp"],
                 "takeaways": TAKEAWAYS(S)},
    }
    with open(os.path.join(HERE, "data.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    print("data.js + assets écrits")


if __name__ == "__main__":
    main()
