# Restaurer le patrimoine par inpainting — zelliges marocains

> Le modèle reçoit une image de zellige abîmée et propose **plusieurs façons cohérentes** de compléter la zone manquante.

Projet 1 du module *IA générative visuelle* (EMSI, 5ᵉ année, 2026-2027).
**Équipe :** Alae Lahbichi · Haythame Benladoul · Mohamed Rayan Souleimani — **Encadrant :** Mohammed El Hassouni

![Comparaison des trois méthodes](results/figures/comparaison.png)

## Ce que fait le projet

| | Méthode | Principe | Propositions |
|---|---|---|---|
| 1 | **OpenCV Telea** (baseline) | propage les couleurs des bords, sans apprentissage | 1 |
| 2 | **GAN** | générateur U-Net à convolutions dilatées + discriminateur PatchGAN | 1 (le bruit est ignoré) |
| 3 | **VQ-VAE + PixelCNN** | image → grille 32×32 de codes, le PixelCNN conditionnel tire au sort les codes manquants | **plusieurs, variées** |

Masques générés automatiquement : **carré, irrégulier, central** × **10 %, 20 %, 40 %**.
Évaluation : PSNR du trou, SSIM, LPIPS, diversité des propositions, temps, mémoire GPU.

## Installation

```bash
git clone https://github.com/AlaeLahbichi/Restaurer-le-patrimoine-par-inpainting-.git
cd Restaurer-le-patrimoine-par-inpainting-
pip install -r requirements.txt
python data/download.py          # jeu Moroccan Zellige (Kaggle, ~37 Mo) → data/raw/
```

## Lancer

```bash
python -m src.train --model all  # VQ-VAE → PixelCNN, puis GAN  (~2 h sur Apple M3 Pro)
python -m src.evaluate           # température sur la validation, métriques, figures → results/
python demo/app.py               # démo Gradio : peindre la zone abîmée → 4 propositions
uvicorn demo.api.main:app --port 8000   # API FastAPI + interface web → http://localhost:8000
```

**Le plus simple :** ouvrir [`notebooks/00_projet_complet.ipynb`](notebooks/00_projet_complet.ipynb) dans Google Colab ou Kaggle (GPU T4) et tout exécuter. Le notebook est autonome : il télécharge les données, entraîne, évalue et lance la démo.

Dans la 3ᵉ cellule : `TRAIN = "auto"` n'entraîne que les modèles absents de `checkpoints/` (les poids déjà présents sont rechargés), `TRAIN = True` réentraîne tout, `MAX_MINUTES = 20` limite le temps par modèle.

### API FastAPI

`uvicorn demo.api.main:app --port 8000` puis ouvrir http://localhost:8000 : charger une image, peindre la zone abîmée (ou générer un masque carré / irrégulier / central), choisir la méthode ou « Comparer les 3 », obtenir les propositions. Documentation interactive sur `/docs`.

🎬 **Vidéo de démonstration** (2 min 35) : [demo/video_demo_plateforme.mp4](demo/video_demo_plateforme.mp4) — chargement d'une image, les trois formes de masque (10 / 20 / 40 %), masque peint à la main, chaque modèle seul puis la comparaison des trois sur plusieurs zelliges.

| Route | Rôle |
|---|---|
| `GET /api/health` | état, device, température PixelCNN retenue |
| `GET /api/methods` | `opencv`, `gan`, `vqvae_pixelcnn` |
| `POST /api/mask` | masque artificiel (`kind`, `ratio`, `seed`) en PNG base64 |
| `POST /api/inpaint` | `image` + `mask` (PNG, blanc = trou), `method` (ou `all`), `n`, `temperature` → propositions en PNG base64 |

## Résultats principaux

| Méthode | Zone | PSNR trou (dB) | SSIM | LPIPS | Diversité |
|---|---|---|---|---|---|
| GAN | 10 % | 12.49 | 0.923 | 0.056 | 0.004 |
| GAN | 20 % | 12.20 | 0.839 | 0.121 | 0.007 |
| GAN | 40 % | 11.96 | 0.665 | 0.238 | 0.017 |
| OpenCV (Telea) | 10 % | 12.30 | 0.913 | 0.099 | 0.000 |
| OpenCV (Telea) | 20 % | 12.00 | 0.820 | 0.195 | 0.000 |
| OpenCV (Telea) | 40 % | 11.80 | 0.634 | 0.362 | 0.000 |
| VQ-VAE + PixelCNN | 10 % | 9.56 | 0.892 | 0.068 | 0.048 |
| VQ-VAE + PixelCNN | 20 % | 9.44 | 0.786 | 0.129 | 0.092 |
| VQ-VAE + PixelCNN | 40 % | 9.30 | 0.572 | 0.244 | 0.180 |

*Moyenne sur les 3 formes de masque, 120 images de test. PSNR dans le trou seul ; ↑ = plus haut est mieux, ↓ = plus bas est mieux.*

| Méthode | Paramètres | 4 propositions | Mémoire |
|---|---|---|---|
| OpenCV (Telea) | 0 | 3 ms | – |
| GAN | 9,7 M | 0,018 s | 165 Mo |
| VQ-VAE + PixelCNN | 8,4 M | 2,7 s | 427 Mo |

- **Le GAN est le meilleur en moyenne** (LPIPS 0,139, SSIM 0,809), mais ses 4 propositions sont presque identiques.
- **VQ-VAE + PixelCNN est le seul vraiment diversifié** (diversité 0,106, contre 0,009 pour le GAN) et obtient le meilleur LPIPS sur les grands trous en bloc (carré et central à 40 %).
- **OpenCV** est instantané mais devient flou dès 20 % (LPIPS 0,219 en moyenne).
- Plus le trou est grand, plus toutes les métriques se dégradent ; au-delà de 20 %, la géométrie du zellige n'est plus reconstruite.

![Comparaison](results/figures/comparaison.png)
![Propositions](results/figures/propositions.png)


## Organisation

```
README.md
notebooks/   00_projet_complet (autonome) · 01_donnees · 02_baseline · 03_modeles · 04_evaluation · 05_demo
src/         masks · data · baseline · vqvae · pixelcnn · gan · inpaint · metrics · train · evaluate · figures
configs/     default.yaml (tous les hyperparamètres)
data/        download.py · DATA_CARD.md · split.csv (sans les images)
results/     figures/ · metrics.csv · metrics_per_image.csv · efficiency.csv · temperature.csv · logs/
demo/        app.py (Gradio) · api/ (FastAPI + interface web)
report/      rapport (docx + pdf) et son générateur
docs/        LICENCES.md · MODEL_CARD.md · ETHIQUE.md
scripts/     build_notebooks.py · summary.py
```

Les poids des modèles (`checkpoints/`) et les images (`data/raw/`) ne sont pas versionnés.

## Documents

- [Fiche de révision (PDF, 8 pages)](explication%20/FICHE_REVISION.pdf) : tout le pipeline, avec code couleur et schémas
- [Rapport complet (PDF, 39 pages)](report/rapport_inpainting_zellige.pdf) · [version courte (PDF)](report/rapport_court_inpainting_zellige.pdf)
- [Fiche des données](data/DATA_CARD.md) · [Fiche du modèle](docs/MODEL_CARD.md) · [Licences](docs/LICENCES.md) · [Réflexion éthique](docs/ETHIQUE.md)

## Références

- van den Oord et al., *Neural Discrete Representation Learning* (VQ-VAE), NeurIPS 2017
- van den Oord et al., *Conditional Image Generation with PixelCNN Decoders*, NeurIPS 2016
- Isola et al., *Image-to-Image Translation with Conditional Adversarial Networks* (PatchGAN), CVPR 2017
- Telea, *An Image Inpainting Technique Based on the Fast Marching Method*, 2004
- Zhang et al., *The Unreasonable Effectiveness of Deep Features as a Perceptual Metric* (LPIPS), CVPR 2018
