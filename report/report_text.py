"""Textes d'analyse écrits après lecture des figures de results/figures/.
Utilisés par report/build_report.py, présentation/build.py et présentation/build_pptx.py."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
from summary import fr  # noqa: E402

# 4.2 Comparaison visuelle (figure comparaison.png)
VISUAL = [
    "**OpenCV** prolonge les couleurs des bords : sur un petit trou, il reste discret, mais sur un trou de 40 % il "
    "dessine une croix floue sans aucun motif. Il ne peut pas inventer ce qu'il ne voit pas.",
    "**Le GAN** garde des couleurs cohérentes avec le carreau. Sur le masque irrégulier, il prolonge les étoiles de façon "
    "crédible. Sur les grands trous, le résultat devient flou, avec une texture en damier caractéristique des "
    "générateurs convolutifs.",
    "**VQ-VAE + PixelCNN** produit une texture plus nette, mais peu organisée : une mosaïque de taches dont les "
    "couleurs ne viennent pas toujours du carreau (du bleu dans un carreau orange). La reconstruction du VQ-VAE seul est "
    "pourtant fidèle (figure 2) : la limite vient du PixelCNN, qui ne prédit le bon code que dans 11 % des cas.",
    "Aucune méthode ne retrouve la **géométrie** d'un zellige (une rosace, une étoile à 8 branches) quand le trou en "
    "couvre le centre.",
]

# 4.4 Effet de la forme du masque
MASK_COMMENT = (
    "Les **masques irréguliers** sont les plus faciles pour les trois méthodes : chaque pixel manquant reste proche d'un "
    "pixel connu. Le **masque central** est le plus difficile. Le classement change avec la taille : le GAN gagne sur les "
    "petits trous et les traits, alors que **VQ-VAE + PixelCNN obtient le meilleur LPIPS sur les grands blocs** (carré 40 % : "
    "0,246 contre 0,268 pour le GAN ; central 40 % : 0,259 contre 0,287). Quand il manque beaucoup d'information, une "
    "texture nette, même imparfaite, est perçue comme plus proche qu'un aplat flou. Le PSNR de VQ-VAE + PixelCNN reste "
    "à 9,4 dB quelle que soit la taille : ses couleurs s'écartent de l'original pixel à pixel."
)

# 4.6 Cas d'échec (figure echecs.png)
FAILURES = [
    "Les pires cas sont tous des **masques centraux de 40 %** sur des zelliges **très denses** (rosaces, étoiles "
    "imbriquées) : LPIPS de 0,46 à 0,49.",
    "Le modèle remplit le trou avec une texture « confettis » qui reprend les couleurs locales mais efface la **rosace "
    "centrale** : la structure globale et la symétrie ne sont pas apprises.",
    "Causes probables : le PixelCNN génère dans l'ordre de lecture et ne « voit » pas la symétrie du motif ; chaque code "
    "couvre 4×4 pixels, ce qui laisse peu de place aux détails fins ; enfin, 1 092 images d'entraînement suffisent à peine "
    "pour apprendre la loi de 1 024 codes parmi 512.",
]


def CONCLUSION(S):
    o = S["overall"]
    return [
        "Ce projet compare trois façons de restaurer une zone manquante dans des carreaux de zellige : une méthode "
        "classique (OpenCV), un GAN et un modèle génératif en deux étages (VQ-VAE + PixelCNN). Toute la chaîne est "
        "reproductible : données publiques, masques fixés par graine, configuration unique et notebook autonome exécutable "
        "sur Colab.",
        f"Sur {S['n_eval']} images de test et neuf configurations de masques, **le GAN obtient les meilleures moyennes** "
        f"(LPIPS {fr(o.loc['gan', 'lpips'], 3)}, SSIM {fr(o.loc['gan', 'ssim'], 3)}), devant VQ-VAE + PixelCNN "
        f"(LPIPS {fr(o.loc['vqvae_pixelcnn', 'lpips'], 3)}) et OpenCV ({fr(o.loc['opencv', 'lpips'], 3)}). "
        "VQ-VAE + PixelCNN reprend l'avantage sur les grands trous en bloc et c'est **la seule méthode qui propose de "
        f"vraies alternatives** : sa diversité ({fr(o.loc['vqvae_pixelcnn', 'diversity_lpips'], 3)}) est environ "
        f"{fr(o.loc['vqvae_pixelcnn', 'diversity_lpips'] / max(o.loc['gan', 'diversity_lpips'], 1e-6), 0)} fois celle du GAN.",
        "La taille du trou est le facteur décisif : toutes les métriques se dégradent de 10 % à 40 %, OpenCV le plus "
        "vite. Au-delà de 20 %, aucune méthode ne reconstruit la géométrie du motif : les résultats sont des **hypothèses "
        "plausibles**, à présenter comme telles.",
        "Les pistes les plus prometteuses : remplacer le PixelCNN par un transformeur masqué (MaskGIT), plus rapide et "
        "qui voit tout le contexte ; exploiter la symétrie des zelliges (rotation, miroir) ; travailler en 256×256 ; et "
        "faire juger les propositions par des artisans (maâlems).",
    ]


# Diapo « comparaison visuelle » (HTML <b> accepté)
SLIDE_VISUAL = [
    "<b>OpenCV</b> : étale les bords, croix floue sur les grands trous.",
    "<b>GAN</b> : couleurs justes, prolonge bien les traits ; flou au-delà de 20 %.",
    "<b>VQ-VAE + PixelCNN</b> : texture nette mais mosaïque de couleurs ; meilleur LPIPS sur les grands blocs.",
    "Aucune méthode ne retrouve la <b>géométrie</b> d'une rosace masquée en son centre.",
]


def TAKEAWAYS(S):
    o = S["overall"]
    return [
        ("GAN : le plus fidèle",
         f"LPIPS {fr(o.loc['gan', 'lpips'], 3)} et SSIM {fr(o.loc['gan', 'ssim'], 3)} : couleurs fidèles, rapide "
         f"({fr(S['sec4']['gan'], 2)} s pour 4 propositions), mais il répète la même réponse."),
        ("PixelCNN : le plus créatif",
         f"Diversité {fr(o.loc['vqvae_pixelcnn', 'diversity_lpips'], 3)}, meilleur sur les grands blocs ; "
         "mais la texture reste désorganisée et l'échantillonnage est lent."),
        ("La taille du trou décide",
         "Au-delà de 20 %, la géométrie du zellige est perdue : les sorties sont des hypothèses, jamais l'original."),
    ]
