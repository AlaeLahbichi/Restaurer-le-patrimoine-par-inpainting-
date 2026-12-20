"""Démo : charger une image, peindre la zone abîmée, obtenir 4 propositions.
Lancement : python demo/app.py"""
import os
import sys

import gradio as gr
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from src.inpaint import LABELS, Inpainter  # noqa: E402
from src.masks import central_mask  # noqa: E402
from src.utils import get_device, load_config  # noqa: E402

cfg = load_config()
SIZE = cfg["image_size"]
inp = Inpainter(cfg, get_device())
CHOICES = {v: k for k, v in LABELS.items()}


def square_crop(img, size, resample):
    w, h = img.size
    s = min(w, h)
    img = img.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    return img.resize((size, size), resample)


def extract(editor):
    bg = Image.fromarray(editor["background"]).convert("RGB")
    mask = np.zeros(bg.size[::-1], np.float32)
    for layer in editor.get("layers") or []:
        layer = np.asarray(layer)
        if layer.ndim == 3 and layer.shape[2] == 4:
            mask = np.maximum(mask, (layer[..., 3] > 0).astype(np.float32))
    img = np.asarray(square_crop(bg, SIZE, Image.BICUBIC))
    m = np.asarray(square_crop(Image.fromarray((mask * 255).astype(np.uint8)), SIZE, Image.NEAREST)) > 127
    if m.sum() == 0:
        m = central_mask(SIZE, 0.2) > 0
    return img, m.astype(np.float32)


def run(editor, method_label):
    if editor is None or editor.get("background") is None:
        raise gr.Error("Charge d'abord une image.")
    img, m = extract(editor)
    damaged = img.copy()
    damaged[m > 0.5] = 255
    props = inp.propose(img, m, CHOICES[method_label], 4)
    big = lambda a: Image.fromarray(a).resize((256, 256), Image.NEAREST)
    return big(damaged), [big(p) for p in props]


EX_DIR = os.path.join(ROOT, "demo", "examples")
examples = sorted(os.path.join(EX_DIR, f) for f in os.listdir(EX_DIR)) if os.path.isdir(EX_DIR) else []

with gr.Blocks(title="Restauration de zelliges") as app:
    gr.Markdown("## Restauration de zelliges par inpainting\n"
                "1. Charge une image  2. Peins la zone abîmée au pinceau  3. Choisis la méthode  4. **Restaurer**")
    with gr.Row():
        editor = gr.ImageEditor(type="numpy", label="Image + zone à restaurer", height=420,
                                brush=gr.Brush(colors=["#ffffff"], default_size=18))
        with gr.Column():
            method = gr.Radio(list(CHOICES), value=LABELS["vqvae_pixelcnn"], label="Méthode")
            btn = gr.Button("Restaurer", variant="primary")
            damaged = gr.Image(label="Entrée du modèle (128×128)", height=200)
    gallery = gr.Gallery(label="4 propositions", columns=4, height=300)
    if examples:
        gr.Examples(examples, inputs=editor)
    btn.click(run, [editor, method], [damaged, gallery])

if __name__ == "__main__":
    app.launch()
