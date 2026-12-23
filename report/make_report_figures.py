"""Schémas et figures propres au rapport complet (report/assets/).
Usage : python report/make_report_figures.py"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "assets")
DATA = os.path.join(ROOT, "data", "raw", "moroccan-zellige")

INK, MUTED, LINE = "#1f2a37", "#5b6675", "#9aa4b1"
FILL = {"in": "#eef2f7", "cv": "#dbeafe", "gan": "#fde4d6", "vq": "#d3f4ea", "out": "#f3f4f6", "api": "#ede9fe"}
EDGE = {"in": "#64748b", "cv": "#257de0", "gan": "#e76624", "vq": "#00a888", "out": "#64748b", "api": "#7c3aed"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def box(ax, x, y, w, h, text, kind="in", size=9.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=FILL[kind], ec=EDGE[kind], lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.35)
    return (x, y, w, h)


def arrow(ax, a, b, text=None, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=13, lw=1.3, color=LINE,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))
    if text:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.12, text, ha="center", va="bottom", fontsize=8.5, color=MUTED)


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def right(b):
    return (b[0] + b[2], b[1] + b[3] / 2)


def left(b):
    return (b[0], b[1] + b[3] / 2)


def fig_dataset():
    df = pd.read_csv(os.path.join(ROOT, "data", "split.csv"))
    rows = [("Zelliges marocains", df[df.label == "zellige"].sample(6, random_state=3)),
            ("Autres motifs", df[df.label == "autre_motif"].sample(6, random_state=3))]
    fig, axes = plt.subplots(2, 6, figsize=(10, 3.7))
    for r, (title, sub) in enumerate(rows):
        for c, p in enumerate(sub.path):
            im = Image.open(os.path.join(DATA, p)).convert("RGB")
            s = min(im.size)
            im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
            axes[r, c].imshow(im.resize((160, 160)))
            axes[r, c].set_xticks([]); axes[r, c].set_yticks([])
            for sp in axes[r, c].spines.values():
                sp.set_color("#cbd5e1")
        axes[r, 0].set_ylabel(title, fontsize=10, color=INK, labelpad=8)
    fig.tight_layout(w_pad=0.4, h_pad=0.6)
    save(fig, "donnees_exemples.png")


def fig_pipeline():
    fig, ax = canvas(12, 4.2)
    a = box(ax, 0.2, 1.6, 1.9, 1.0, "Image de zellige\n128 × 128", "in")
    b = box(ax, 2.6, 1.6, 1.9, 1.0, "Masque\ncarré · irrégulier\ncentral (10–40 %)", "in", 8.8)
    m1 = box(ax, 5.2, 3.0, 2.6, 0.9, "OpenCV Telea\n(sans apprentissage)", "cv")
    m2 = box(ax, 5.2, 1.65, 2.6, 0.9, "GAN\nU-Net + PatchGAN", "gan")
    m3 = box(ax, 5.2, 0.3, 2.6, 0.9, "VQ-VAE + PixelCNN\n(probabiliste)", "vq")
    o = box(ax, 8.5, 1.6, 1.6, 1.0, "1 à 4\npropositions", "out")
    e = box(ax, 10.5, 1.6, 1.35, 1.0, "Évaluation\nPSNR · SSIM\nLPIPS · diversité", "out", 8.3)
    arrow(ax, right(a), left(b))
    for m in (m1, m2, m3):
        arrow(ax, right(b), left(m))
        arrow(ax, right(m), left(o))
    arrow(ax, right(o), left(e))
    save(fig, "schema_pipeline.png")


def fig_gan():
    fig, ax = canvas(12, 4.4)
    i = box(ax, 0.1, 1.7, 2.0, 1.2, "Entrée (5 canaux)\nimage masquée\n+ masque + bruit", "in", 8.8)
    enc = box(ax, 2.6, 1.7, 1.9, 1.2, "Encodeur U-Net\n3 sous-\néchantillonnages", "gan", 8.8)
    dil = box(ax, 5.0, 1.7, 1.9, 1.2, "4 conv. dilatées\ntaux 2 · 4 · 8 · 1", "gan", 8.8)
    dec = box(ax, 7.4, 1.7, 1.9, 1.2, "Décodeur U-Net\n+ connexions\nde saut", "gan", 8.8)
    comp = box(ax, 9.8, 1.7, 2.0, 1.2, "Composition\ntrou ← généré\nreste ← original", "out", 8.8)
    d = box(ax, 9.8, 0.05, 2.0, 1.05, "PatchGAN (norm.\nspectrale) : vrai / faux\npar zone", "gan", 8.3)
    los = box(ax, 4.2, 0.05, 4.6, 1.05, "Perte du générateur :\n6 × L1(trou) + 1 × L1(reste) + 0,1 × hinge adversariale", "out", 8.6)
    for p, q in ((i, enc), (enc, dil), (dil, dec), (dec, comp)):
        arrow(ax, right(p), left(q))
    arrow(ax, (10.8, 1.7), (10.8, 1.1))
    arrow(ax, left(d), right(los))
    ax.annotate("", xy=(8.35, 2.9), xytext=(3.55, 2.9),
                arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.1, connectionstyle="arc3,rad=-0.25", ls="--"))
    ax.text(5.95, 3.75, "connexions de saut", ha="center", fontsize=8.5, color=MUTED)
    save(fig, "schema_gan.png")


def fig_vq():
    fig, ax = canvas(12, 4.6)
    i = box(ax, 0.1, 2.6, 1.8, 1.1, "Image abîmée\n128 × 128", "in")
    enc = box(ax, 2.4, 2.6, 1.9, 1.1, "Encodeur\nVQ-VAE\n(÷ 4)", "vq", 8.8)
    g = box(ax, 4.8, 2.6, 2.1, 1.1, "Grille 32 × 32\ncodes ∈ {0…511}\n+ jetons [MASK]", "vq", 8.6)
    c = box(ax, 4.8, 0.7, 2.1, 1.1, "CondNet non causal\n8 blocs dilatés\n(voit tout le contexte)", "vq", 8.3)
    p = box(ax, 7.4, 1.65, 2.0, 1.1, "PixelCNN à portes\n12 couches\ntirage code par code", "vq", 8.3)
    dec = box(ax, 9.9, 1.65, 1.9, 1.1, "Décodeur VQ-VAE\n→ 4 propositions\n(trou seulement)", "out", 8.3)
    arrow(ax, right(i), left(enc)); arrow(ax, right(enc), left(g))
    arrow(ax, (5.85, 2.6), (5.85, 1.8))
    arrow(ax, right(g), (7.4, 2.45)); arrow(ax, right(c), (7.4, 1.95))
    arrow(ax, right(p), left(dec))
    ax.text(8.4, 3.2, "× 4 tirages (T = 1,0)", ha="center", fontsize=8.8, color=EDGE["vq"], fontweight="bold")
    box(ax, 0.1, 0.4, 4.0, 1.5, "Dictionnaire EMA de 512 vecteurs (D = 64)\nperplexité ≈ 441 : presque tous\nles codes sont utilisés", "in", 8.6)
    save(fig, "schema_vqvae_pixelcnn.png")


def fig_api():
    fig, ax = canvas(12, 3.8)
    n = box(ax, 0.1, 1.2, 2.6, 1.5, "Navigateur\nindex.html : canevas\npinceau, masques auto,\nchoix de la méthode", "api", 8.6)
    f = box(ax, 3.4, 1.2, 2.9, 1.5, "FastAPI (uvicorn)\nGET /api/health · /methods\nPOST /api/mask\nPOST /api/inpaint", "api", 8.6)
    m = box(ax, 7.0, 1.2, 2.5, 1.5, "Inpainter (src/)\nOpenCV · GAN · VQ-VAE\n+ PixelCNN\nverrou GPU (MPS/CUDA)", "out", 8.6)
    r = box(ax, 10.1, 1.2, 1.8, 1.5, "Réponse JSON\nPNG en base64\n+ temps de calcul", "out", 8.6)
    arrow(ax, right(n), left(f), "image + masque PNG")
    arrow(ax, right(f), left(m)); arrow(ax, right(m), left(r))
    ax.annotate("", xy=(1.4, 1.2), xytext=(11.0, 1.2),
                arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.1, connectionstyle="arc3,rad=0.25", ls="--"))
    ax.text(6.2, 0.05, "affichage des propositions", ha="center", fontsize=8.5, color=MUTED)
    save(fig, "schema_api.png")


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in (fig_dataset, fig_pipeline, fig_gan, fig_vq, fig_api):
        f()


if __name__ == "__main__":
    main()
    print("ok")
