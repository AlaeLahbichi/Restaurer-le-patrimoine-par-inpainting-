# Licences

## Code du projet

Code écrit par l'équipe (Alae Lahbichi, Haythame Benladoul, Mohamed Rayan Souleimani), sous licence **MIT**, dans le cadre d'un projet pédagogique EMSI (encadrant : Mohammed El Hassouni).

## Données

| Source | Licence | Usage |
|---|---|---|
| Moroccan Zellige — Kaggle `anassiguedmi/moroccan-zellige` | DbCL-1.0 | entraînement / validation / test, usage pédagogique |

Les images ne sont **pas** redistribuées dans ce dépôt : `data/download.py` les télécharge depuis Kaggle. Seul `data/split.csv` (liste des chemins et du découpage) est versionné.

Aucune image Wikimedia Commons n'a été ajoutée. Pour ajouter des images, compléter le fichier `data/sources.csv` avec les colonnes `fichier, auteur, url, licence`, comme le demande le sujet.

## Bibliothèques

| Bibliothèque | Licence |
|---|---|
| PyTorch, torchvision | BSD-3-Clause |
| OpenCV | Apache-2.0 |
| scikit-image | BSD-3-Clause |
| lpips (Zhang et al., 2018) | BSD-2-Clause |
| Gradio | Apache-2.0 |
| NumPy, pandas, Matplotlib | BSD / PSF |
| three.js (présentation web) | MIT |

## Méthodes reprises de la littérature

- VQ-VAE : van den Oord et al., *Neural Discrete Representation Learning*, NeurIPS 2017.
- Gated PixelCNN : van den Oord et al., *Conditional Image Generation with PixelCNN Decoders*, NeurIPS 2016.
- PatchGAN / pix2pix : Isola et al., CVPR 2017. Perte hinge + normalisation spectrale : Miyato et al., ICLR 2018.
- Inpainting de Telea : A. Telea, *An Image Inpainting Technique Based on the Fast Marching Method*, 2004.
- LPIPS : Zhang et al., *The Unreasonable Effectiveness of Deep Features as a Perceptual Metric*, CVPR 2018.
