# Fiche des modèles

Projet : **Restaurer le patrimoine par inpainting** (zelliges marocains). EMSI, 5ᵉ année IASDR, 2026-2027.
Équipe : Alae Lahbichi, Haythame Benladoul, Mohamed Rayan Souleimani. Encadrant : Mohammed El Hassouni.

## Usage prévu

Proposer des complétions **plausibles** d'une zone manquante dans une photo de zellige (128×128), pour aider à visualiser une restauration.
Les sorties sont des **hypothèses visuelles**, pas une reconstitution historique : elles ne remplacent ni l'avis d'un restaurateur ni les documents d'archive.

**Hors champ :** restauration réelle d'œuvres sans expertise humaine, images haute résolution, motifs très éloignés du jeu d'entraînement (visages, paysages), toute présentation d'une sortie comme « l'état d'origine ».

## Modèles

| | Baseline | GAN | VQ-VAE + PixelCNN |
|---|---|---|---|
| Principe | diffusion des bords (Telea, OpenCV) | U-Net générateur + discriminateur PatchGAN | images → grille 32×32 de codes ; un PixelCNN prédit les codes du trou |
| Paramètres | 0 | 9,69 M (G) + 1,25 M (D) | 8,40 M (VQ-VAE + PixelCNN) |
| Propositions multiples | non (déterministe) | oui, bruit z (peu varié en pratique) | oui, échantillonnage (température choisie sur la validation) |
| Pertes | – | L1 (×6 dans le trou, ×1 ailleurs) + hinge adversariale ×0,1 | VQ-VAE : MSE + engagement (β = 0,25), dictionnaire EMA ; PixelCNN : entropie croisée sur les codes masqués |
| Entraînement | – | 80 époques, Adam 2e-4, lots de 16 | VQ-VAE 100 époques ; PixelCNN 80 époques, OneCycle 3e-4 |

Détails : `configs/default.yaml`, `src/vqvae.py`, `src/pixelcnn.py`, `src/gan.py`.

## Données

Jeu Kaggle `anassiguedmi/moroccan-zellige` (licence DbCL-1.0) : 1 560 images, 983 zelliges et 577 autres motifs (surtout des azulejos).
Redimensionnement en 128×128 ; découpage 70/15/15 avec la graine 42 (1 092 / 234 / 234). Voir `data/DATA_CARD.md`.
Les masques sont **artificiels** : carrés, irréguliers (traits) et centraux, couvrant 10, 20 ou 40 % de l'image.

## Matériel et coût

Entraîné sur Apple M3 Pro (MPS, 18 Go de mémoire partagée). Temps de calcul : VQ-VAE ≈ 10 min, PixelCNN ≈ 64 min, GAN ≈ 49 min.
Moins de 0,5 Go de mémoire GPU à l'inférence (165 Mo pour le GAN, 427 Mo pour VQ-VAE + PixelCNN) : compatible avec la limite de 12 Go de VRAM (Colab / Kaggle T4).

## Évaluation

Sur 120 images de test × 3 types de masque × 3 tailles, avec des masques fixés par graine.
Métriques : PSNR (image entière et trou seul), SSIM, LPIPS (AlexNet), diversité (LPIPS moyen entre les 4 propositions), temps et mémoire.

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


## Limites connues

- Résolution 128×128 : les détails fins (joints, émail) sont lissés.
- Les grands trous centraux (40 %) restent difficiles : la géométrie de l'étoile n'est pas toujours respectée.
- Le GAN produit des propositions presque identiques (le bruit z est en partie ignoré).
- Le PixelCNN est lent à l'échantillonnage (génération code par code).
- Le jeu est petit et mélange zelliges et azulejos : les sorties peuvent emprunter le style d'une autre tradition.

## Éthique

Voir `docs/ETHIQUE.md` : risque de « fausse authenticité », obligation de signaler toute image restaurée par IA, respect des licences.
