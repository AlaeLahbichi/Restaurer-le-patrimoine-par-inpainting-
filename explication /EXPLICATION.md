# Comprendre et présenter le projet

**Restaurer le patrimoine par inpainting.** Alae Lahbichi, Haythame Benladoul, Mohamed Rayan Souleimani. Encadrant : Mohammed El Hassouni.

---

## 1. Le projet en 30 secondes

On prend une photo de zellige, on **efface une partie** (un trou), et on demande à trois méthodes de **remplir le trou** :

1. **OpenCV** : une méthode classique, sans apprentissage ;
2. **un GAN** : un réseau qui apprend à « peindre » le trou ;
3. **VQ-VAE + PixelCNN** : un modèle qui découpe l'image en « pièces de puzzle » et devine les pièces manquantes.

On compare leurs résultats **en chiffres** et **en images**, et on regarde ce qui se passe quand le trou grandit (10 %, 20 %, 40 %).
On livre aussi une **démo** : on charge une image, on peint la zone abîmée, et on obtient **4 propositions**.

> **Inpainting** = « peindre à l'intérieur » : reconstruire une zone manquante d'une image.

---

## 2. Les données

- Jeu Kaggle **Moroccan Zellige** : **1 560 images**, dont 983 zelliges et 577 autres motifs (surtout des azulejos portugais).
- Toutes les images sont redimensionnées en **128×128** pour tenir dans la mémoire et entraîner vite.
- Découpage **70 / 15 / 15** : 1 092 images pour l'entraînement, 234 pour la validation (réglages) et 234 pour le test (note finale).
- La graine **42** fixe le hasard : tout le monde obtient le même découpage.

**Pourquoi garder les azulejos ?** Il y a plus d'exemples à apprendre, et ce sont aussi des motifs géométriques répétitifs. Ce choix est indiqué dans la fiche des données.

---

## 3. Les trous (masques)

On fabrique nous-mêmes les zones manquantes, car on ne dispose pas de vrais zelliges abîmés avec leur original intact. L'avantage : **on connaît la vérité** et on peut donc noter les méthodes.

| Type | À quoi ça ressemble | Ce que ça simule |
|---|---|---|
| **Carré** | un bloc placé au hasard | un carreau tombé |
| **Irrégulier** | des traits épais | des fissures, des rayures |
| **Central** | un bloc au centre | le cas le plus dur : le cœur du motif manque |

Chaque type existe en **3 tailles : 10 %, 20 % et 40 %** de l'image.
À l'entraînement, les trous sont **tirés au hasard à chaque fois**, pour que le modèle ne mémorise pas un masque précis.

---

## 4. Les trois méthodes, simplement

### 4.1 OpenCV (Telea), la référence

- Elle **étale les couleurs des bords vers l'intérieur** du trou, comme de la peinture qui coule.
- Aucun apprentissage, instantanée.
- Bonne sur les petits trous ; donne une tache floue sur les grands, car elle ne « connaît » pas les motifs.

**Pourquoi l'avoir mise ?** Le sujet demande une méthode simple. Elle sert d'étalon : un modèle d'IA doit faire mieux.

### 4.2 Le GAN, le faussaire et l'expert

- **Le générateur** (le faussaire) reçoit l'image trouée et remplit le trou. C'est un **U-Net** : il réduit l'image pour comprendre le contexte, puis la reconstruit, avec des « raccourcis » qui gardent les détails.
- **Le discriminateur** (l'expert) regarde de petits morceaux de l'image (**PatchGAN**) et dit « vrai » ou « faux ».
- Les deux s'entraînent l'un contre l'autre : le faussaire apprend à tromper l'expert.
- On ajoute une perte **L1** (écart pixel à pixel avec l'original), **6 fois plus forte dans le trou**, pour que le résultat reste fidèle.
- Pour avoir **plusieurs propositions**, on ajoute un bruit aléatoire z. En pratique, le GAN l'ignore en grande partie : ses 4 propositions se ressemblent beaucoup. C'est un défaut connu, l'« effondrement de mode ».

### 4.3 VQ-VAE + PixelCNN, le puzzle

C'est la méthode « générative » du projet. Elle se fait en **deux étages** :

**Étage 1 : le VQ-VAE transforme l'image en puzzle.**
- Un **encodeur** réduit l'image de 128×128 pixels à une **grille de 32×32 cases**.
- Chaque case est remplacée par **la pièce la plus proche dans un catalogue de 512 pièces** (le *dictionnaire*, ou *codebook*).
- Un **décodeur** sait reconstruire l'image à partir de ces numéros de pièces.
- L'image devient donc une grille de 1 024 numéros entre 0 et 511.

**Étage 2 : le PixelCNN devine les pièces manquantes.**
- On repère les cases touchées par le trou.
- Le PixelCNN les remplit **une par une, de gauche à droite et de haut en bas**, comme on lit un livre.
- Pour chaque case, il donne **une probabilité pour chacune des 512 pièces**, puis on **tire au sort** selon ces probabilités.
- Il regarde les cases déjà posées (couches *masquées* : il ne triche pas en regardant les suivantes) et **toute l'image visible autour du trou** (un réseau de conditionnement).
- Enfin, le décodeur du VQ-VAE transforme la grille complétée en image.

**Pourquoi c'est intéressant :** comme on tire au sort, **chaque essai donne une proposition différente**. On obtient naturellement 4 restaurations possibles, ce que demande la démo.

**La température** règle le hasard du tirage : basse, il choisit presque toujours la pièce la plus probable (prudent, répétitif) ; haute, il ose davantage (varié, mais parfois bruité). On l'a **choisie sur la validation**, et le meilleur score est obtenu à **T = 1,0**.

---

## 5. Comment on note les méthodes

| Métrique | Ce qu'elle mesure | Meilleur si |
|---|---|---|
| **PSNR** (dB) | l'écart pixel à pixel avec l'original ; on le calcule aussi **dans le trou seul** | plus haut ↑ |
| **SSIM** | la ressemblance de structure (contours, contrastes) | plus haut ↑ (max 1) |
| **LPIPS** | la différence **perçue par un réseau de neurones**, proche de l'œil humain | plus bas ↓ |
| **Diversité** | à quel point les 4 propositions diffèrent entre elles (LPIPS moyen entre elles) | plus haut ↑ |
| **Temps / mémoire** | le coût pour produire 4 propositions | plus bas ↓ |

**Point important pour le jury :** le PSNR **favorise les images floues**. Une moyenne grise « prudente » est proche de tout en moyenne. Un modèle génératif qui invente un motif net, mais un peu décalé, est puni en PSNR alors qu'il paraît plus réaliste. C'est pour cela qu'on regarde aussi le **LPIPS** et **les images**.

Les masques du test sont **fixés par graine** : les trois méthodes sont notées exactement sur les mêmes trous.

---

## 6. Résultats

### Les chiffres (moyenne sur les 3 formes de masque)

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

### Ce qu'il faut dire au jury

1. **Le GAN gagne en moyenne** : LPIPS 0,139, contre 0,147 pour VQ-VAE + PixelCNN et 0,219 pour OpenCV. Ses couleurs sont fidèles et il est rapide (0,02 s pour 4 propositions).
2. **Mais le GAN se répète** : ses 4 propositions sont presque identiques (diversité 0,009). VQ-VAE + PixelCNN est **environ 12 fois plus varié** (0,106) : c'est le seul qui offre de vrais choix.
3. **Sur les grands trous en bloc (40 %), VQ-VAE + PixelCNN passe devant le GAN** en LPIPS (central : 0,259 contre 0,287). Quand il manque beaucoup d'information, une texture nette est jugée plus proche qu'un aplat flou.
4. **Son PSNR est le plus bas (~9,4 dB)** : il invente des taches de couleurs qui ne sont pas au bon endroit. C'est exactement l'exemple où le PSNR et l'œil ne sont pas d'accord.
5. **La taille du trou décide de tout** : de 10 % à 40 %, toutes les métriques se dégradent, et OpenCV le plus vite (LPIPS +0,26).
6. **Limite honnête** : le VQ-VAE reconstruit très bien les images (figure de reconstruction), mais le PixelCNN ne devine le bon code que dans **11 %** des cas. Le résultat ressemble à une mosaïque de couleurs plutôt qu'à un vrai motif géométrique. Aucune méthode ne retrouve une rosace masquée en son centre.

**Coût :** OpenCV 3 ms, GAN 0,018 s et VQ-VAE + PixelCNN 2,7 s pour 4 propositions. Moins de 0,5 Go de mémoire GPU et environ 2 h d'entraînement au total.

**Les figures à montrer :** `results/figures/comparaison.png`, `propositions.png`, `metriques_vs_taille.png`, `diversite.png` et `echecs.png`.


---

## 7. La démo

Il y a deux interfaces, au choix :

- **Gradio** : `python demo/app.py`. Elle est simple, et c'est aussi celle du notebook Colab.
- **FastAPI** : `uvicorn demo.api.main:app --port 8000`, puis ouvrir http://localhost:8000.

Le déroulé est le même dans les deux :
1. charger une image ;
2. **peindre** la zone abîmée au pinceau, ou générer un masque automatique ;
3. choisir la méthode, ou « Comparer les 3 » ;
4. obtenir **4 propositions**.

Avec FastAPI, la page `/docs` montre aussi l'API documentée automatiquement.

**Conseil pour la soutenance :** lancez la démo **avant** de commencer et gardez l'onglet ouvert. Montrez un petit trou, où tout marche, puis un grand trou central, où l'on voit les différences et la diversité du PixelCNN.

---

## 8. Plan de soutenance (10 minutes)

| Temps | Diapos | Qui | Message clé |
|---|---|---|---|
| 0:00 – 1:00 | Titre, contexte | Alae | Les zelliges s'abîment ; l'IA peut proposer des restaurations. |
| 1:00 – 2:30 | Données, masques | Haythame | 1 560 images, 128×128, découpage 70/15/15, 3 types × 3 tailles. |
| 2:30 – 5:00 | Les 3 méthodes | Mohamed Rayan | Étaler les bords, le faussaire et l'expert, le puzzle de codes. |
| 5:00 – 7:30 | Résultats | Alae | Tableau, images, courbe selon la taille du trou, diversité. |
| 7:30 – 9:00 | Démo en direct | Haythame | Peindre un trou, obtenir 4 propositions. |
| 9:00 – 10:00 | Limites, éthique, conclusion | Mohamed Rayan | Ce sont des hypothèses, pas l'original ; pistes d'amélioration. |

Répartition indicative : adaptez-la, mais **chacun doit parler** et pouvoir répondre sur toutes les parties.

---

## 9. Questions probables du jury, avec les réponses

**Pourquoi des trous artificiels et pas de vrais zelliges abîmés ?**
Pour connaître l'image d'origine et pouvoir **mesurer** l'erreur. Avec un vrai zellige abîmé, on ne sait pas à quoi il ressemblait.

**Pourquoi 128×128 ?**
Pour respecter la limite de 12 Go de VRAM et entraîner en un temps raisonnable. Le PixelCNN génère case par case : en 256×256, la grille passerait de 1 024 à 4 096 cases et la génération serait 4 fois plus longue.

**Pourquoi le GAN donne-t-il des propositions presque identiques ?**
La perte L1 pousse vers **une seule** réponse, la plus proche en moyenne, et le générateur apprend à ignorer le bruit z. C'est l'effondrement de mode. Le PixelCNN, lui, modélise une **distribution de probabilités** : le tirage au sort donne naturellement de la variété.

**Pourquoi le PixelCNN est-il lent ?**
Il est **autorégressif** : chaque case dépend des précédentes, donc on les génère l'une après l'autre. On a limité le coût en ne générant que les cases du trou et en coupant le calcul aux lignes déjà utiles.

**Quel est l'intérêt du VQ-VAE ? Pourquoi ne pas faire le PixelCNN directement sur les pixels ?**
On passe de 128×128×3 = 49 152 valeurs à une grille de 32×32 = 1 024 codes : c'est **48 fois moins** d'étapes à générer. Et chaque code représente un petit motif, pas un pixel isolé.

**Que veut dire le masque de type A dans le PixelCNN ?**
La première couche ne voit **pas** la case qu'elle doit prédire, seulement celles d'avant. Sinon le modèle « tricherait » en copiant la réponse. On l'a vérifié par un test : modifier une case ne change que les prédictions des cases suivantes.

**Comment avez-vous choisi la température ?**
Sur la **validation**, jamais sur le test. On a essayé de 0,5 à 1,0 et retenu celle qui minimise le LPIPS : **1,0**.

**Que signifie la perplexité du VQ-VAE (~441) ?**
C'est le nombre de pièces du dictionnaire **réellement utilisées** : environ 441 sur 512. Le dictionnaire est donc bien exploité. Les codes inutilisés sont réinitialisés pendant l'entraînement.

**Le PSNR d'OpenCV est bon : est-ce la meilleure méthode ?**
Pas forcément. Le PSNR favorise le flou ; regardez le LPIPS et les images. Sur les grands trous, OpenCV donne une tache lisse sans motif.

**Comment le modèle s'utilise-t-il en vrai ?**
Comme un **outil d'aide** : il propose plusieurs hypothèses, et un restaurateur choisit ou s'en inspire. On ne présente jamais une sortie comme « l'original » ; c'est notre point éthique principal.

**Que feriez-vous avec plus de temps ?**
- une résolution plus élevée ;
- un modèle de diffusion ou un transformeur à la place du PixelCNN, plus rapide grâce à la génération en parallèle ;
- une contrainte de symétrie, car les zelliges sont souvent symétriques ;
- de vraies photos de zelliges abîmés, évaluées par des artisans.

**Est-ce que ça tient sur Colab ?**
Oui. L'inférence utilise moins de 0,5 Go et l'entraînement complet a pris environ 2 h sur notre Mac M3 Pro (non mesuré sur T4). Le notebook `00_projet_complet.ipynb` est autonome.

---

## 10. Petit lexique

| Mot | Sens simple |
|---|---|
| Époque | un passage complet sur toutes les images d'entraînement |
| Encodeur / décodeur | compresser l'image / la reconstruire |
| Codebook (dictionnaire) | le catalogue de 512 « pièces » du VQ-VAE |
| Autorégressif | qui génère un élément après l'autre, chacun dépendant des précédents |
| U-Net | réseau en forme de U : il compresse puis reconstruit, avec des raccourcis |
| PatchGAN | discriminateur qui juge de petits morceaux de l'image plutôt que l'image entière |
| Hinge loss | perte du GAN qui arrête de pousser quand le discriminateur est déjà sûr de lui |
| Validation / test | réglages / note finale (on ne touche jamais au test pour régler) |
| Graine (seed) | nombre qui fixe le hasard pour pouvoir refaire l'expérience |
