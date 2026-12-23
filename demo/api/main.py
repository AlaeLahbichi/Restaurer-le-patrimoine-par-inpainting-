"""API FastAPI de restauration de zelliges.
Lancement : uvicorn demo.api.main:app --port 8000   (depuis la racine du dépôt)
Docs interactives : http://localhost:8000/docs"""
import base64
import io
import os
import sys
import threading
import time

import numpy as np
import pandas as pd
import torch
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from src.inpaint import LABELS, METHODS, Inpainter  # noqa: E402
from src.masks import make_mask  # noqa: E402
from src.utils import get_device, load_config, sync, to_tensor, to_uint8  # noqa: E402

cfg = load_config()
SIZE = cfg["image_size"]
TEMP_CSV = os.path.join(cfg["results_dir"], "temperature.csv")
if os.path.exists(TEMP_CSV):  # température choisie sur la validation
    t = pd.read_csv(TEMP_CSV)
    cfg["pixelcnn"]["temperature"] = float(t.loc[t.lpips.idxmin(), "temperature"])

inp = Inpainter(cfg, get_device())
lock = threading.Lock()  # un seul passage GPU à la fois
HERE = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Restaurer le patrimoine par inpainting",
              description="Zelliges marocains : OpenCV, GAN et VQ-VAE + PixelCNN", version="1.0")


def square_crop(img, resample):
    w, h = img.size
    s = min(w, h)
    img = img.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    return img.resize((SIZE, SIZE), resample)


def read_image(data):
    try:
        return Image.open(io.BytesIO(data))
    except Exception as e:
        raise HTTPException(400, f"image illisible : {e}")


def b64png(arr):
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def masked_view(img, mask):
    out = img.copy()
    out[mask] = (236, 236, 236)
    return out


def infer(method, img, mask, n, temperature):
    with lock:
        t0 = time.perf_counter()
        x = to_tensor(img)[None].to(inp.device)
        m = torch.from_numpy(mask.astype(np.float32))[None, None].to(inp.device)
        if method == "vqvae_pixelcnn":
            out = inp.vq(x, m, n, temperature=temperature)
        else:
            out = inp.run(method, x, m, n)
        outs = list(to_uint8(out[:, 0]))
        sync(inp.device)
        return outs, time.perf_counter() - t0


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(HERE, "static", "index.html"))


@app.get("/api/health")
def health():
    return {"status": "ok", "device": str(inp.device), "image_size": SIZE,
            "temperature": cfg["pixelcnn"]["temperature"]}


@app.get("/api/methods")
def methods():
    return [{"id": k, "label": LABELS[k]} for k in METHODS]


@app.post("/api/mask")
def artificial_mask(kind: str = Form("square"), ratio: float = Form(0.2), seed: int = Form(0)):
    """Masque artificiel (square / irregular / central) au ratio demandé."""
    if kind not in ("square", "irregular", "central"):
        raise HTTPException(400, "kind doit être square, irregular ou central")
    if not 0.01 <= ratio <= 0.6:
        raise HTTPException(400, "ratio entre 0.01 et 0.6")
    m = make_mask(kind, ratio, SIZE, np.random.default_rng(seed)) > 0.5
    return {"mask": b64png((m * 255).astype(np.uint8)), "ratio": float(m.mean())}


@app.post("/api/inpaint")
async def inpaint(image: UploadFile = File(...), mask: UploadFile = File(...),
                  method: str = Form("vqvae_pixelcnn"), n: int = Form(4),
                  temperature: float | None = Form(None)):
    """image : n'importe quelle image ; mask : PNG où le blanc (ou l'alpha) marque la zone à reconstruire.
    method : opencv | gan | vqvae_pixelcnn | all. Renvoie l'image masquée et n propositions (128x128)."""
    if method not in (*METHODS, "all"):
        raise HTTPException(400, f"méthode inconnue : {method}")
    n = max(1, min(n, 8))
    img = np.asarray(square_crop(read_image(await image.read()).convert("RGB"), Image.BICUBIC))
    mimg = read_image(await mask.read())
    alpha = mimg.getchannel("A") if mimg.mode in ("RGBA", "LA") else None
    # l'alpha ne compte que s'il varie (PNG transparent) ; un PNG opaque se lit en niveaux de gris
    mimg = alpha if alpha is not None and alpha.getextrema()[0] < 255 else mimg.convert("L")
    m = np.asarray(square_crop(mimg, Image.NEAREST)) > 127
    if m.sum() == 0:
        raise HTTPException(400, "le masque est vide : dessinez la zone à restaurer")

    results = []
    for meth in (METHODS if method == "all" else (method,)):
        outs, dt = infer(meth, img, m, 1 if meth == "opencv" else n, temperature)
        results.append({"method": meth, "label": LABELS[meth], "seconds": round(dt, 3),
                        "proposals": [b64png(o) for o in outs]})
    return {"masked": b64png(masked_view(img, m)), "original": b64png(img),
            "hole_ratio": round(float(m.mean()), 3), "results": results}
