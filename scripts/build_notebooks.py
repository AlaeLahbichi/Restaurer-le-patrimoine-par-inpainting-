"""Génère les notebooks à partir du code de src/ (une seule source de vérité).
Usage : python scripts/build_notebooks.py"""
import os
import re

import nbformat as nbf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB = os.path.join(ROOT, "notebooks")
MODULES = ["utils", "masks", "data", "baseline", "vqvae", "pixelcnn", "gan", "inpaint", "metrics",
           "train", "evaluate", "figures"]
TITLES = {"utils": "Outils", "masks": "Masques (carré, irrégulier, central)", "data": "Données",
          "baseline": "Méthode simple : OpenCV Telea", "vqvae": "VQ-VAE", "pixelcnn": "PixelCNN conditionnel",
          "gan": "GAN (U-Net + PatchGAN)", "inpaint": "Inpainting : les 3 méthodes", "metrics": "Métriques",
          "train": "Entraînement", "evaluate": "Évaluation", "figures": "Figures"}
TEAM = "Alae Lahbichi · Haythame Benladoul · Mohamed Rayan Souleimani — encadré par Mohammed El Hassouni"


def module_code(name):
    src = open(os.path.join(ROOT, "src", f"{name}.py")).read()
    src = re.split(r"\ndef main\(\):", src)[0]
    src = re.split(r'\nif __name__ == "__main__":', src)[0]
    src = re.sub(r"^from src[^\n(]*\([^)]*\)", "", src, flags=re.M)
    lines = [l for l in src.splitlines()
             if not l.startswith("from src") and not l.startswith("matplotlib.use")
             and not re.match(r"^import matplotlib$", l)]
    code = "\n".join(lines).strip()
    return re.sub(r"\n{3,}", "\n\n\n", code)


def md(s):
    return nbf.v4.new_markdown_cell(s)


def code(s):
    return nbf.v4.new_code_cell(s.strip())


def save(cells, name):
    nb = nbf.v4.new_notebook()
    nb.cells = cells
    nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                   "language_info": {"name": "python"}, "accelerator": "GPU"}
    nbf.write(nb, os.path.join(NB, name))
    print("écrit", name)


def complete_notebook():
    cfg_yaml = open(os.path.join(ROOT, "configs", "default.yaml")).read()
    cells = [
        md("# Restauration du patrimoine par inpainting — zelliges marocains\n"
           f"{TEAM}\n\n"
           "Notebook complet et autonome : données → masques → OpenCV / GAN / VQ-VAE + PixelCNN → évaluation → démo.\n"
           "Fonctionne sur **Google Colab ou Kaggle (GPU T4, < 12 Go de VRAM)** ou en local (CUDA / Apple MPS / CPU)."),
        code("%pip install -q lpips kagglehub scikit-image gradio pyyaml"),
        code(f'''
import os, glob, time, itertools, random
import numpy as np, pandas as pd, yaml, cv2, torch
import torch.nn as nn, torch.nn.functional as F
import matplotlib.pyplot as plt
from IPython.display import Image as IPImage, display

if os.path.basename(os.getcwd()) == "notebooks":   # travailler depuis la racine du dépôt
    os.chdir("..")

TRAIN = "auto"          # "auto" : n'entraîne que les modèles sans poids dans checkpoints/ ; True : tout réentraîner ; False : jamais
MAX_MINUTES = None      # limite de temps par modèle (ex. 20 sur Colab)

CONFIG = """
{cfg_yaml.strip()}
"""
cfg = yaml.safe_load(CONFIG)
os.makedirs(cfg["ckpt_dir"], exist_ok=True)
'''),
    ]
    for name in MODULES:
        cells += [md(f"## {TITLES[name]}"), code(module_code(name))]
    cells += [
        md("## 1. Données : téléchargement, découpage 70/15/15, masques"),
        code('''
seed_everything(cfg["seed"])
device = get_device()
if not os.path.isdir(cfg["data_dir"]):
    import kagglehub, shutil
    path = kagglehub.dataset_download("anassiguedmi/moroccan-zellige")
    inner = os.path.join(path, "moroccan-zellige")
    shutil.copytree(inner if os.path.isdir(inner) else path, cfg["data_dir"], dirs_exist_ok=True)

df = make_split(cfg["data_dir"], cfg["split_csv"], tuple(cfg["split"].values()), cfg["seed"])
train_imgs, val_imgs, test_imgs = (load_split(df, cfg["data_dir"], s, cfg["image_size"]) for s in ("train", "val", "test"))
print(device, train_imgs.shape, val_imgs.shape, test_imgs.shape)
print(df.groupby(["split", "label"]).size().unstack())
'''),
        code('''
fig_dir = ensure_dir(os.path.join(cfg["results_dir"], "figures"))
fig_masks(test_imgs[3], f"{fig_dir}/masques.png")
display(IPImage(f"{fig_dir}/masques.png", width=520))
'''),
        md("## 2. Entraînement\nVQ-VAE (image → codes) puis PixelCNN (prédit les codes manquants), et GAN."),
        code('''
def need(name):
    return TRAIN is True or (TRAIN == "auto" and not os.path.exists(os.path.join(cfg["ckpt_dir"], f"{name}.pt")))

print({k: ("à entraîner" if need(k) else "poids existants") for k in ("vqvae", "pixelcnn", "gan_G")})
'''),
        code('''
if need("vqvae"):
    train_vqvae(cfg, device, train_imgs, val_imgs, max_minutes=MAX_MINUTES)
'''),
        code('''
if need("pixelcnn"):
    vqvae = Inpainter(cfg, device).vqvae
    train_pixelcnn(cfg, device, vqvae, train_imgs, val_imgs, max_minutes=MAX_MINUTES)
'''),
        code('''
if need("gan_G"):
    train_gan(cfg, device, train_imgs, val_imgs, max_minutes=MAX_MINUTES)
'''),
        code('''
inp = Inpainter(cfg, device)
fig_training(cfg, f"{fig_dir}/entrainement.png")
fig_vqvae_recon(inp, test_imgs, device, f"{fig_dir}/vqvae_reconstruction.png")
display(IPImage(f"{fig_dir}/entrainement.png", width=900))
display(IPImage(f"{fig_dir}/vqvae_reconstruction.png", width=700))
'''),
        md("## 3. Évaluation\nTempérature du PixelCNN choisie sur la validation, puis mêmes masques pour toutes "
           "les méthodes : 3 types × 3 tailles sur le jeu de test."),
        code('''
temp_df, best_t = select_temperature(cfg, device, inp, val_imgs)
temp_df.to_csv(f"{cfg['results_dir']}/temperature.csv", index=False)
print("température retenue :", best_t)
'''),
        code('''
per_image, agg = evaluate(cfg, device, inp, test_imgs)
eff = efficiency(cfg, device, inp, test_imgs)
per_image.to_csv(f"{cfg['results_dir']}/metrics_per_image.csv", index=False)
agg.to_csv(f"{cfg['results_dir']}/metrics.csv", index=False)
eff.to_csv(f"{cfg['results_dir']}/efficiency.csv", index=False)
display(agg.groupby(["method", "ratio"])[["psnr_hole", "ssim", "lpips", "diversity_lpips"]].mean().round(3))
display(eff.round(3))
'''),
        code('''
make_all_figures(cfg, device, inp, test_imgs, per_image, agg)
for f in ["temperature", "comparaison", "propositions", "metriques_vs_taille", "diversite", "echecs"]:
    display(IPImage(f"{fig_dir}/{f}.png", width=850))
'''),
        md("## 4. Démo interactive\nCharger une image, peindre la zone abîmée, obtenir 4 propositions."),
        code('''
import gradio as gr
from PIL import Image

def restore(editor, method):
    bg = Image.fromarray(editor["background"]).convert("RGB")
    mask = np.zeros(bg.size[::-1], np.float32)
    for layer in editor.get("layers") or []:
        layer = np.asarray(layer)
        if layer.ndim == 3 and layer.shape[2] == 4:
            mask = np.maximum(mask, (layer[..., 3] > 0).astype(np.float32))
    s = cfg["image_size"]
    img = np.asarray(bg.resize((s, s), Image.BICUBIC))
    m = (np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((s, s), Image.NEAREST)) > 127).astype(np.float32)
    if m.sum() == 0:
        m = central_mask(s, 0.2)
    props = inp.propose(img, m, {v: k for k, v in LABELS.items()}[method], 4)
    return [Image.fromarray(p).resize((256, 256), Image.NEAREST) for p in props]

demo = gr.Interface(restore,
    [gr.ImageEditor(type="numpy", brush=gr.Brush(colors=["#ffffff"])), gr.Radio(list(LABELS.values()), value=LABELS["vqvae_pixelcnn"])],
    gr.Gallery(columns=4), title="Restauration de zelliges")
demo.launch(share=True)
'''),
    ]
    save(cells, "00_projet_complet.ipynb")


HEADER = '''
import os, sys
if os.path.basename(os.getcwd()) == "notebooks":
    os.chdir("..")
sys.path.insert(0, os.getcwd())
from IPython.display import Image as IPImage, display
from src.utils import load_config, get_device, seed_everything, ensure_dir
cfg = load_config(); seed_everything(cfg["seed"]); device = get_device()
'''


def small_notebooks():
    save([md("# 01 · Données"), code(HEADER), code('''
from src.data import make_split, load_split
from src.figures import fig_masks
df = make_split(cfg["data_dir"], cfg["split_csv"], tuple(cfg["split"].values()), cfg["seed"])
display(df.groupby(["split", "label"]).size().unstack())
test = load_split(df, cfg["data_dir"], "test", cfg["image_size"])
fig_masks(test[3], "results/figures/masques.png")
display(IPImage("results/figures/masques.png", width=520))
''')], "01_donnees.ipynb")

    save([md("# 02 · Baseline OpenCV (sans apprentissage)"), code(HEADER), code('''
import numpy as np
from src.data import make_split, load_split
from src.baseline import opencv_inpaint
from src.evaluate import fixed_masks
from src.metrics import psnr, ssim
df = make_split(cfg["data_dir"], cfg["split_csv"])
test = load_split(df, cfg["data_dir"], "test", cfg["image_size"])
for ratio in cfg["masks"]["ratios"]:
    masks = fixed_masks(len(test), "square", ratio, cfg["image_size"], cfg["seed"])
    outs = [opencv_inpaint(i, m) for i, m in zip(test, masks)]
    print(f"{int(ratio*100)}%  PSNR trou {np.mean([psnr(o, i, m) for o, i, m in zip(outs, test, masks)]):.2f} dB"
          f"  SSIM {np.mean([ssim(o, i) for o, i in zip(outs, test)]):.3f}")
''')], "02_baseline.ipynb")

    save([md("# 03 · Entraînement des modèles\nVQ-VAE → PixelCNN, puis GAN. Poids sauvés dans `checkpoints/`."),
          code(HEADER), code('''
from src.data import make_split, load_split
from src.train import train_vqvae, train_pixelcnn, train_gan
df = make_split(cfg["data_dir"], cfg["split_csv"])
tr, va = (load_split(df, cfg["data_dir"], s, cfg["image_size"]) for s in ("train", "val"))
ensure_dir(cfg["ckpt_dir"])
vqvae = train_vqvae(cfg, device, tr, va)
pixelcnn = train_pixelcnn(cfg, device, vqvae, tr, va)
gen = train_gan(cfg, device, tr, va)
''')], "03_modeles.ipynb")

    save([md("# 04 · Évaluation\nPSNR, SSIM, LPIPS, diversité, temps et mémoire."), code(HEADER), code('''
from src.data import make_split, load_split
from src.inpaint import Inpainter
from src.evaluate import evaluate, efficiency, select_temperature
from src.figures import make_all_figures
df = make_split(cfg["data_dir"], cfg["split_csv"])
test, val = (load_split(df, cfg["data_dir"], s, cfg["image_size"]) for s in ("test", "val"))
inp = Inpainter(cfg, device)
temp_df, best_t = select_temperature(cfg, device, inp, val)
temp_df.to_csv("results/temperature.csv", index=False)
per_image, agg = evaluate(cfg, device, inp, test)
display(agg.groupby(["method", "ratio"])[["psnr_hole", "ssim", "lpips", "diversity_lpips"]].mean().round(3))
display(efficiency(cfg, device, inp, test).round(3))
make_all_figures(cfg, device, inp, test, per_image, agg)
for f in ["comparaison", "propositions", "metriques_vs_taille", "diversite"]:
    display(IPImage(f"results/figures/{f}.png", width=850))
''')], "04_evaluation.ipynb")

    save([md("# 05 · Démo\nLance l'application Gradio (`demo/app.py`)."), code(HEADER), code('''
import runpy
runpy.run_path("demo/app.py")["app"].launch(share=True)
''')], "05_demo.ipynb")


if __name__ == "__main__":
    complete_notebook()
    small_notebooks()
