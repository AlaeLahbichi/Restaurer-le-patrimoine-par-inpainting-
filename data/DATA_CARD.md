# Fiche des données

| Élément | Valeur |
|---|---|
| Jeu | **Moroccan Zellige** — Kaggle `anassiguedmi/moroccan-zellige` |
| URL | https://www.kaggle.com/datasets/anassiguedmi/moroccan-zellige |
| Licence | DbCL-1.0 (Database Contents License) |
| Taille | 1 560 images JPEG, 256 × 256, ~37,5 Mo |
| Contenu | 983 images de zelliges marocains (`true`) + 577 images d'autres carreaux décoratifs, surtout azulejos (`false`) |
| Utilisation | Les deux classes sont des motifs géométriques répétitifs : elles sont toutes utilisées pour l'inpainting. L'étiquette sert seulement à l'analyse. |

## Préparation

1. `python data/download.py` télécharge le jeu dans `data/raw/` (ignoré par Git).
2. Redimensionnement en **128 × 128** (recadrage carré centré + bicubique).
3. Nouveau découpage aléatoire (graine 42), enregistré dans `data/split.csv` :

| Split | Zellige | Autre motif | Total |
|---|---|---|---|
| train (70 %) | 695 | 397 | 1 092 |
| val (15 %) | 148 | 86 | 234 |
| test (15 %) | 140 | 94 | 234 |

4. Masques générés automatiquement (`src/masks.py`) : **carré**, **irrégulier** (traits de pinceau), **central**, couvrant **10 %, 20 %, 40 %** de l'image. À l'entraînement : type et taille tirés au hasard (5–45 %). Au test : masques fixes (même graine) pour comparer les méthodes équitablement.

## Colonnes de `split.csv`

| Colonne | Exemple | Sens |
|---|---|---|
| `path` | `test/false/image_001.jpg` | chemin relatif à `data/raw/moroccan-zellige/` |
| `label` | `zellige` / `autre_motif` | dossier d'origine `true` / `false` |
| `split` | `train` / `val` / `test` | notre découpage 70/15/15 |

## Limites

- Images collectées sur le web par l'auteur du jeu : la licence DbCL couvre la base, pas forcément chaque image. Usage strictement pédagogique.
- Quelques quasi-doublons possibles entre images (même mur photographié plusieurs fois).
