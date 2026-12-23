"""Rapport de projet complet (DOCX + PDF) dans le style du compte rendu EMSI.
Les chiffres viennent de results/ via scripts/summary.py ; la version courte est build_report_court.py.
Usage : python report/build_report.py"""
import os
import re
import sys

import fitz
import pandas as pd
import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build_report_court import (BODY_FONT, CAPTION, CODE_FONT, HEAD_FONT, NAVY, SLATE, body, borders,  # noqa: E402
                                bottom_rule, bullet, float_picture, heading, page_number_footer, rich,
                                set_font, shade, table, to_pdf, toc_line)
from make_report_figures import main as make_figures  # noqa: E402
from report_text import FAILURES, MASK_COMMENT, VISUAL  # noqa: E402
from summary import LABEL, MASK_FR, METHODS, fr, load  # noqa: E402

FIG = os.path.join(ROOT, "results", "figures")
ASSETS = os.path.join(HERE, "assets")
OUT_DOCX = os.path.join(HERE, "rapport_inpainting_zellige.docx")
TEAM = ("Alae Lahbichi", "Haythame Benladoul", "Mohamed Rayan Souleimani")

REFS = [
    "A. Telea, « An Image Inpainting Technique Based on the Fast Marching Method », *Journal of Graphics Tools*, vol. 9, n° 1, 2004.",
    "M. Bertalmio, G. Sapiro, V. Caselles, C. Ballester, « Image Inpainting », *SIGGRAPH*, 2000.",
    "A. Criminisi, P. Pérez, K. Toyama, « Region Filling and Object Removal by Exemplar-Based Image Inpainting », *IEEE Transactions on Image Processing*, vol. 13, n° 9, 2004.",
    "C. Barnes, E. Shechtman, A. Finkelstein, D. B. Goldman, « PatchMatch: A Randomized Correspondence Algorithm for Structural Image Editing », *ACM Transactions on Graphics (SIGGRAPH)*, 2009.",
    "I. Goodfellow et al., « Generative Adversarial Nets », *NeurIPS*, 2014.",
    "D. Pathak, P. Krähenbühl, J. Donahue, T. Darrell, A. Efros, « Context Encoders: Feature Learning by Inpainting », *CVPR*, 2016.",
    "S. Iizuka, E. Simo-Serra, H. Ishikawa, « Globally and Locally Consistent Image Completion », *ACM Transactions on Graphics (SIGGRAPH)*, 2017.",
    "J. Yu, Z. Lin, J. Yang, X. Shen, X. Lu, T. Huang, « Generative Image Inpainting with Contextual Attention », *CVPR*, 2018.",
    "G. Liu, F. Reda, K. Shih, T.-C. Wang, A. Tao, B. Catanzaro, « Image Inpainting for Irregular Holes Using Partial Convolutions », *ECCV*, 2018.",
    "J. Yu, Z. Lin, J. Yang, X. Shen, X. Lu, T. Huang, « Free-Form Image Inpainting with Gated Convolution », *ICCV*, 2019.",
    "C. Zheng, T.-J. Cham, J. Cai, « Pluralistic Image Completion », *CVPR*, 2019.",
    "R. Suvorov et al., « Resolution-robust Large Mask Inpainting with Fourier Convolutions », *WACV*, 2022.",
    "A. van den Oord, N. Kalchbrenner, K. Kavukcuoglu, « Pixel Recurrent Neural Networks », *ICML*, 2016.",
    "A. van den Oord, N. Kalchbrenner, O. Vinyals, L. Espeholt, A. Graves, K. Kavukcuoglu, « Conditional Image Generation with PixelCNN Decoders », *NeurIPS*, 2016.",
    "A. van den Oord, O. Vinyals, K. Kavukcuoglu, « Neural Discrete Representation Learning », *NeurIPS*, 2017.",
    "A. Razavi, A. van den Oord, O. Vinyals, « Generating Diverse High-Fidelity Images with VQ-VAE-2 », *NeurIPS*, 2019.",
    "J. Peng, D. Liu, S. Xu, H. Li, « Generating Diverse Structure for Image Inpainting with Hierarchical VQ-VAE », *CVPR*, 2021.",
    "P. Esser, R. Rombach, B. Ommer, « Taming Transformers for High-Resolution Image Synthesis », *CVPR*, 2021.",
    "H. Chang, H. Zhang, L. Jiang, C. Liu, W. T. Freeman, « MaskGIT: Masked Generative Image Transformer », *CVPR*, 2022.",
    "A. Lugmayr, M. Danelljan, A. Romero, F. Yu, R. Timofte, L. Van Gool, « RePaint: Inpainting using Denoising Diffusion Probabilistic Models », *CVPR*, 2022.",
    "O. Ronneberger, P. Fischer, T. Brox, « U-Net: Convolutional Networks for Biomedical Image Segmentation », *MICCAI*, 2015.",
    "P. Isola, J.-Y. Zhu, T. Zhou, A. Efros, « Image-to-Image Translation with Conditional Adversarial Networks », *CVPR*, 2017.",
    "T. Miyato, T. Kataoka, M. Koyama, Y. Yoshida, « Spectral Normalization for Generative Adversarial Networks », *ICLR*, 2018.",
    "J. H. Lim, J. C. Ye, « Geometric GAN », arXiv:1705.02894, 2017.",
    "Z. Wang, A. C. Bovik, H. R. Sheikh, E. P. Simoncelli, « Image Quality Assessment: From Error Visibility to Structural Similarity », *IEEE Transactions on Image Processing*, vol. 13, n° 4, 2004.",
    "R. Zhang, P. Isola, A. Efros, E. Shechtman, O. Wang, « The Unreasonable Effectiveness of Deep Features as a Perceptual Metric », *CVPR*, 2018.",
    "D. P. Kingma, J. Ba, « Adam: A Method for Stochastic Optimization », *ICLR*, 2015.",
    "L. N. Smith, N. Topin, « Super-Convergence: Very Fast Training of Neural Networks Using Large Learning Rates », *SPIE Defense + Commercial Sensing*, 2019.",
    "anassiguedmi, « Moroccan Zellige » (jeu de données), Kaggle, licence DbCL-1.0, https://www.kaggle.com/datasets/anassiguedmi/moroccan-zellige.",
    "G. Bradski, « The OpenCV Library », *Dr. Dobb's Journal of Software Tools*, 2000.",
]
CITE = {k: i + 1 for i, k in enumerate(
    ["telea", "bertalmio", "criminisi", "patchmatch", "gan", "ce", "glcic", "ca", "pconv", "gated", "pic", "lama",
     "pixelrnn", "pixelcnn", "vqvae", "vqvae2", "peng", "vqgan", "maskgit", "repaint", "unet", "pix2pix", "sn",
     "hinge", "ssim", "lpips", "adam", "onecycle", "data", "opencv"])}


def c(*keys):
    return "[" + ", ".join(str(CITE[k]) for k in keys) + "]"


def caption(doc, text, after=10, before=0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.keep_with_next = before > 0
    set_font(p.add_run(text), size=10.5, italic=True, color=CAPTION)


def code_block(doc, text, size=8.6):
    t = doc.add_table(rows=1, cols=1)
    borders(t._tbl, "D0D7DE", ("top", "left", "bottom", "right"), 4)
    cell = t.rows[0].cells[0]
    shade(cell, "F6F8FA")
    cell.paragraphs[0].paragraph_format.space_after = Pt(0)
    for i, line in enumerate(text.strip("\n").split("\n")):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        set_font(p.add_run(line if line else " "), CODE_FONT, size, color=RGBColor(0x24, 0x29, 0x2F))
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def build(S, pages):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.3)
    sec.top_margin, sec.bottom_margin = Cm(2.3), Cm(2.2)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = BODY_FONT, Pt(11.5)
    st.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), BODY_FONT)
    for lvl in (1, 2, 3):
        doc.styles[f"Heading {lvl}"].font.name = HEAD_FONT
        doc.styles[f"Heading {lvl}"].font.color.rgb = RGBColor(0, 0, 0)
    page_number_footer(sec)

    figs, tabs, heads, front = [], [], [], []
    state = {"break": False}

    def title(text, toc=True, front_matter=False):
        """Titre centré souligné, en haut d'une nouvelle page (comme l'exemple)."""
        p = doc.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(text), HEAD_FONT, 16, bold=True, color=RGBColor(0, 0, 0))
        p.paragraph_format.space_after = Pt(22)
        bottom_rule(p)
        if front_matter:
            front.append(text)
        elif toc:
            heads.append((0, text))
        state["break"] = False

    def part(text):
        """Page de séparation « Partie N : … », titre centré au milieu de la page."""
        heads.append((0, text))
        p = doc.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = True
        p.paragraph_format.space_before = Pt(285)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(text), HEAD_FONT, 20, bold=True, color=RGBColor(0, 0, 0))
        state["break"] = True

    def H2(text, new_page=False):
        heads.append((1, text))
        p = heading(doc, text, 2)
        if state["break"] or new_page:
            p.paragraph_format.page_break_before = True
            p.paragraph_format.space_before = Pt(0)
            state["break"] = False

    def H3(text):
        heads.append((2, text))
        heading(doc, text, 3)

    def figure(path, cap, width_cm=15.5):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(6)
        p.add_run().add_picture(path, width=Cm(width_cm))
        figs.append(cap)
        caption(doc, f"Figure {len(figs)} . {cap}")

    def tab(cap, header, rows, widths=None, bold_cells=()):
        tabs.append(cap)
        caption(doc, f"Tableau {len(tabs)} . {cap}", after=4, before=6)
        t = table(doc, header, rows, widths, bold_cells)
        hdr = t.rows[0]._tr.get_or_add_trPr()
        hdr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))  # en-tête répété si le tableau est coupé
        if len(rows) <= 14:  # tableau court : ne jamais le couper
            for row in t.rows[:-1]:
                for cell in row.cells:
                    for par in cell.paragraphs:
                        par.paragraph_format.keep_with_next = True
        return t

    P = lambda key: pages.get("page", {}).get(key, "")

    # ======================= page de garde
    p = doc.add_paragraph()
    green, red = os.path.join(ASSETS, "_green.png"), os.path.join(ASSETS, "_red.png")
    Image.new("RGB", (8, 280), (0, 176, 80)).save(green)
    Image.new("RGB", (8, 8), (165, 0, 33)).save(red)
    float_picture(p, green, 33.64, 36.63, 20.19, 712.45, behind=True)
    float_picture(p, red, 33.64, 751.33, 20.19, 20.19, behind=True)
    float_picture(p, os.path.join(ASSETS, "logo_emsi.png"), 79.24, 53.83, 221.29, 47.85)
    float_picture(p, os.path.join(ASSETS, "logo_honoris.png"), 420.14, 53.83, 122.6, 47.85)

    def cover_line(text, size, before=0, after=10, sup=None, italic=False):
        q = doc.add_paragraph()
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.paragraph_format.space_before = Pt(before)
        q.paragraph_format.space_after = Pt(after)
        set_font(q.add_run(text), HEAD_FONT, size, bold=not italic, italic=italic, color=SLATE)
        if sup:
            r = q.add_run(sup[0]); set_font(r, HEAD_FONT, size * .8, bold=True, color=SLATE); r.font.superscript = True
            set_font(q.add_run(sup[1]), HEAD_FONT, size, bold=True, color=SLATE)

    cover_line("Rapport de projet : Restaurer le", 21, 170, 0)
    cover_line("patrimoine par inpainting", 21, 0, 6)
    cover_line("Inpainting génératif de zelliges marocains", 13, 0, 16, italic=True)
    cover_line("IA Générative Visuelle", 14)
    cover_line("5", 14, sup=("ème", " année"))
    cover_line("IASDR 4 – SG 2", 13, after=2)
    hr = doc.add_paragraph()
    hr.paragraph_format.left_indent = Cm(4.6); hr.paragraph_format.right_indent = Cm(4.6)
    bottom_rule(hr, "000000", 6)

    def left(text, size=13, bold=False, color=None, before=0, after=2):
        q = doc.add_paragraph()
        q.paragraph_format.left_indent = Cm(0.9)
        q.paragraph_format.space_before = Pt(before)
        q.paragraph_format.space_after = Pt(after)
        set_font(q.add_run(text), HEAD_FONT if bold else BODY_FONT, size, bold=bold, color=color)

    left("Réalisé par :", bold=True, color=NAVY, before=80, after=4)
    for name in TEAM:
        left(name)
    left("Encadré par :", bold=True, color=NAVY, before=14, after=4)
    left("Pr. Mohammed El Hassouni")
    q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER; q.paragraph_format.space_before = Pt(56)
    set_font(q.add_run("Année Universitaire : 2026-2027"), HEAD_FONT, 13, bold=True, color=NAVY)

    br, R, T, lb, sp, o = S["by_ratio"], S["ratios"], S["text"], S["labels"], S["split"], S["overall"]
    g = lambda m, r, k: float(br.loc[(m, r), k])
    bm = S["by_mask"]
    cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "default.yaml")))
    div_ratio = o.loc["vqvae_pixelcnn", "diversity_lpips"] / max(o.loc["gan", "diversity_lpips"], 1e-6)
    n_img = sum(sp.values())

    # ======================= remerciements, résumés
    title("REMERCIEMENTS", front_matter=True)
    body(doc, "Nous tenons à exprimer notre profonde gratitude à notre encadrant, **Pr. Mohammed El Hassouni**, pour la "
              "qualité de son enseignement en IA générative visuelle, pour la clarté du sujet proposé et pour ses conseils "
              "tout au long de ce projet.")
    body(doc, "Nous remercions également l'équipe pédagogique de l'**École Marocaine des Sciences de l'Ingénieur (EMSI)** "
              "pour le cadre de formation de la filière Ingénierie Informatique – Intelligence Artificielle et Science des "
              "Données (IASDR), ainsi que l'auteur du jeu de données *Moroccan Zellige*, publié librement sur Kaggle, sans "
              "lequel ce travail n'aurait pas été possible.")
    body(doc, "Enfin, nous adressons nos remerciements aux membres du jury pour le temps consacré à l'évaluation de ce travail.")

    title("RÉSUMÉ", front_matter=True)
    body(doc, f"Les zelliges, mosaïques de céramique emblématiques de l'architecture marocaine, se dégradent avec le temps. "
              f"Ce projet étudie la **restauration automatique des zones manquantes** de ces motifs par *inpainting* "
              f"génératif. Comme plusieurs complétions sont plausibles pour un même trou, l'objectif est un modèle capable "
              f"de **proposer plusieurs restaurations cohérentes**. Trois approches sont comparées sur {n_img} images du jeu "
              f"public *Moroccan Zellige* : une méthode classique sans apprentissage (OpenCV Telea), un GAN (générateur U-Net "
              f"et discriminateur PatchGAN) et un modèle probabiliste en deux étages (VQ-VAE + PixelCNN conditionnel). "
              f"L'évaluation porte sur des masques carrés, irréguliers et centraux couvrant 10, 20 et 40 % de l'image, avec "
              f"les métriques PSNR, SSIM, LPIPS et une mesure de diversité.")
    body(doc, f"Le GAN obtient la meilleure fidélité moyenne (LPIPS {fr(o.loc['gan', 'lpips'], 3)}) devant VQ-VAE + PixelCNN "
              f"({fr(o.loc['vqvae_pixelcnn', 'lpips'], 3)}) et OpenCV ({fr(o.loc['opencv', 'lpips'], 3)}). VQ-VAE + PixelCNN est "
              f"en revanche la seule méthode réellement diverse (diversité environ {fr(div_ratio, 0)} fois supérieure à celle du "
              f"GAN) et devient la meilleure sur les grands trous en bloc. Tous les modèles s'entraînent en "
              f"{fr(S['train_minutes'], 0)} minutes et utilisent moins de 0,5 Go de mémoire GPU à l'inférence. Une démonstration "
              f"web (Gradio et FastAPI) permet de marquer une zone et d'obtenir quatre propositions.")
    rich(doc.add_paragraph(), "**Mots-clés :** inpainting, patrimoine, zellige, GAN, VQ-VAE, PixelCNN, génération "
                              "pluraliste, LPIPS, FastAPI.")

    title("ABSTRACT", front_matter=True)
    body(doc, f"Zellige, the glazed ceramic mosaic of Moroccan architecture, deteriorates over time. This project studies the "
              f"**automatic restoration of missing regions** of these patterns with generative *inpainting*. Since many "
              f"completions are plausible for the same hole, the goal is a model that **proposes several coherent "
              f"restorations**. Three approaches are compared on {n_img} images of the public *Moroccan Zellige* dataset: a "
              f"classical training-free method (OpenCV Telea), a GAN (U-Net generator and PatchGAN discriminator) and a "
              f"two-stage probabilistic model (VQ-VAE + conditional PixelCNN). Square, irregular and central masks covering "
              f"10, 20 and 40 % of the image are evaluated with PSNR, SSIM, LPIPS and a diversity score.")
    body(doc, f"The GAN reaches the best average fidelity (LPIPS {o.loc['gan', 'lpips']:.3f}), ahead of VQ-VAE + PixelCNN "
              f"({o.loc['vqvae_pixelcnn', 'lpips']:.3f}) and OpenCV ({o.loc['opencv', 'lpips']:.3f}). VQ-VAE + PixelCNN is the "
              f"only truly diverse method (about {div_ratio:.0f} times the GAN's diversity) and becomes the best on large "
              f"block-shaped holes. All models train in {S['train_minutes']:.0f} minutes and need less than 0.5 GB of GPU "
              f"memory at inference. A web demo (Gradio and FastAPI) lets the user mark a region and get four proposals.")
    rich(doc.add_paragraph(), "**Keywords:** inpainting, cultural heritage, zellige, GAN, VQ-VAE, PixelCNN, pluralistic "
                              "generation, LPIPS, FastAPI.")

    title("LISTE DES ABRÉVIATIONS", front_matter=True)
    abbr = [("API", "Application Programming Interface"), ("CNN", "Convolutional Neural Network (réseau convolutif)"),
            ("DbCL", "Database Contents License"), ("EMA", "Exponential Moving Average (moyenne mobile exponentielle)"),
            ("GAN", "Generative Adversarial Network (réseau antagoniste génératif)"),
            ("GPU", "Graphics Processing Unit"), ("JSON", "JavaScript Object Notation"),
            ("L1", "Erreur absolue moyenne"),
            ("LPIPS", "Learned Perceptual Image Patch Similarity"), ("MPS", "Metal Performance Shaders (GPU Apple)"),
            ("MSE", "Mean Squared Error (erreur quadratique moyenne)"), ("NLL", "Negative Log-Likelihood"),
            ("PNG", "Portable Network Graphics"), ("PSNR", "Peak Signal-to-Noise Ratio"),
            ("REST", "Representational State Transfer"), ("SSIM", "Structural Similarity Index"),
            ("VQ-VAE", "Vector-Quantized Variational AutoEncoder"), ("VRAM", "Mémoire vidéo du GPU")]
    table(doc, ["Sigle", "Signification"], abbr, [3, 13])

    # ======================= listes
    title("LISTE DES FIGURES", front_matter=True)
    for i, cap in enumerate(pages.get("figs", [])):
        toc_line(doc, f"Figure {i + 1} . {cap}", pages.get("fig", {}).get(i + 1, ""))
    title("LISTE DES TABLEAUX", front_matter=True)
    for i, cap in enumerate(pages.get("tabs", [])):
        toc_line(doc, f"Tableau {i + 1} . {cap}", pages.get("tab", {}).get(i + 1, ""))
    title("TABLE DES MATIÈRES", front_matter=True)
    for t in pages.get("front", []):
        if t != "TABLE DES MATIÈRES" or True:
            toc_line(doc, t, pages.get("front_page", {}).get(t, ""))
    for lvl, text in pages.get("heads", []):
        toc_line(doc, text, pages.get("head", {}).get(text, ""), indent=0.6 * lvl)

    # ======================= introduction
    title("INTRODUCTION GÉNÉRALE")
    body(doc, "Le patrimoine décoratif marocain — zelliges des médersas, plafonds peints, manuscrits enluminés — subit "
              "l'usure du temps : carreaux tombés, fissures, taches d'humidité, restaurations anciennes maladroites. La "
              "restauration manuelle est longue, coûteuse et dépend d'artisans spécialisés, les **maâlems**, de moins en "
              "moins nombreux. La vision par ordinateur offre un outil complémentaire : l'**inpainting**, qui consiste à "
              "reconstruire automatiquement la partie manquante d'une image à partir de ce qui reste visible.")
    body(doc, "Pour un motif de patrimoine, il n'existe pas une seule bonne réponse : derrière un carreau tombé, plusieurs "
              "complétions sont plausibles. Un outil d'aide à la restauration doit donc **proposer plusieurs hypothèses "
              "cohérentes** plutôt qu'une réponse unique, afin de laisser le choix final à l'expert. C'est le cœur de la "
              "problématique de ce projet : *comment générer, à partir d'une image partiellement détruite, plusieurs "
              "complétions à la fois fidèles au motif et différentes entre elles, avec des ressources de calcul limitées ?*")
    body(doc, "Conformément au sujet, nous comparons trois approches de complexité croissante : une méthode classique sans "
              "apprentissage (**OpenCV Telea**), un **GAN** et un modèle probabiliste en deux étages **VQ-VAE + PixelCNN**. "
              "Nous étudions l'effet de la forme et de la taille de la zone manquante, la diversité des propositions et le "
              "coût de calcul, sous la contrainte d'un GPU de 12 Go au plus.")
    body(doc, "Ce rapport est organisé en quatre parties. La **première** présente le contexte, le cahier des charges et "
              "l'état de l'art de l'inpainting. La **deuxième** décrit les données et la méthodologie : masques, modèles et "
              "protocole d'évaluation. La **troisième** détaille la réalisation et analyse les résultats chiffrés et "
              "visuels. La **quatrième** présente la démonstration, la reproductibilité, la gestion du projet et la "
              "réflexion éthique, avant une conclusion qui ouvre sur les perspectives.")

    # ======================= PARTIE 1
    part("Partie 1 : Contexte du projet et état de l'art")
    H2("1.1. Le zellige, un patrimoine fragile")
    body(doc, "Le **zellige** est une mosaïque de petites pièces de terre cuite émaillée, taillées à la main puis assemblées "
              "pour former des motifs géométriques : étoiles à 8, 12 ou 16 branches, rosaces, entrelacs. Ces motifs reposent "
              "sur des règles strictes de **symétrie** (rotations, réflexions) et de **répétition** : une erreur de "
              "restauration se voit immédiatement, car elle casse la régularité du dessin. C'est précisément ce qui rend le "
              "problème intéressant pour un modèle génératif : il doit à la fois respecter les couleurs locales et prolonger "
              "une structure globale.")
    body(doc, "Les dégradations typiques sont la perte d'une ou plusieurs pièces (trou de forme régulière), les fissures et "
              "rayures (zones fines et irrégulières) et la destruction d'une partie centrale d'un panneau (grand bloc). Ces "
              "trois situations correspondent aux trois formes de masques étudiées : **carré**, **irrégulier** et **central**.")
    H2("1.2. Problématique et objectifs")
    body(doc, "Le sujet demande un modèle qui reçoit une image abîmée et **propose plusieurs façons cohérentes** de compléter "
              "la zone manquante. Nous en déduisons les objectifs suivants :")
    for b in ("**O1 – Restaurer** : produire des complétions visuellement cohérentes avec le reste du carreau.",
              "**O2 – Diversifier** : fournir au moins quatre propositions différentes pour une même image.",
              "**O3 – Comparer** : situer une méthode simple, un GAN et VQ-VAE + PixelCNN sur un protocole commun.",
              "**O4 – Analyser** : mesurer l'effet de la forme et de la taille du trou (10, 20 et 40 %).",
              "**O5 – Rester frugal** : entraîner et utiliser les modèles sur un GPU de 12 Go au plus.",
              "**O6 – Démontrer** : livrer une application où l'on charge une image, marque une zone et obtient 4 propositions."):
        bullet(doc, b)
    H2("1.3. Cahier des charges")
    body(doc, "Le tableau suivant reprend les exigences du sujet et la réponse apportée par le projet.")
    tab("Exigences du sujet et réponses apportées", ["Exigence du sujet", "Réponse apportée"],
        [["Données : zelliges, découpage 70/15/15", f"*Moroccan Zellige* (Kaggle), {n_img} images, graine 42"],
         ["Masques carrés, irréguliers, centraux", "`src/masks.py`, 3 formes × 3 tailles (10, 20, 40 %)"],
         ["Méthode simple", "OpenCV Telea (fast marching)"],
         ["GAN", "U-Net à convolutions dilatées + PatchGAN, perte hinge"],
         ["VQ-VAE + PixelCNN", "Dictionnaire EMA 512 codes + Gated PixelCNN conditionnel"],
         ["Entraînement ≤ 12 Go de VRAM", f"< 0,5 Go à l'inférence, {fr(S['train_minutes'], 0)} min d'entraînement"],
         ["Évaluation chiffrée + exemples", "PSNR, SSIM, LPIPS, diversité, temps, mémoire ; 9 figures"],
         ["Démo : 4 propositions", "Gradio (`demo/app.py`) et API FastAPI (`demo/api/`)"],
         ["Dépôt organisé, rapport, soutenance", "GitHub structuré, rapport, présentations web et PowerPoint"]],
        [6.6, 9.4])

    H2("1.4. État de l'art de l'inpainting")
    H3("1.4.1. Méthodes classiques")
    body(doc, f"Les premières méthodes propagent l'information des bords vers l'intérieur du trou. Bertalmio et al. {c('bertalmio')} "
              f"prolongent les lignes de niveau de l'image par des équations aux dérivées partielles. Telea {c('telea')} propose "
              f"une variante rapide fondée sur la méthode du *fast marching* : chaque pixel du trou est estimé comme une "
              f"moyenne pondérée de ses voisins connus, du bord vers le centre ; elle est intégrée à OpenCV {c('opencv')}. Ces "
              f"méthodes fonctionnent bien sur les rayures fines mais produisent un flou sur les grands trous, car elles "
              f"n'inventent aucune structure.")
    body(doc, f"Les méthodes par **exemples** (*exemplar-based*) copient des morceaux de l'image elle-même : Criminisi et al. "
              f"{c('criminisi')} remplissent le trou patch par patch en priorisant les contours, et PatchMatch {c('patchmatch')} "
              f"accélère fortement la recherche du patch le plus semblable. Elles conviennent aux textures répétitives mais "
              f"ne peuvent pas créer un contenu absent de l'image.")
    H3("1.4.2. Méthodes par apprentissage profond")
    body(doc, f"Avec les GAN {c('gan')}, les *Context Encoders* {c('ce')} apprennent à prédire le centre d'une image à l'aide "
              f"d'une perte de reconstruction et d'une perte adversariale. Iizuka et al. {c('glcic')} ajoutent des "
              f"convolutions dilatées et deux discriminateurs (global et local). Yu et al. introduisent l'**attention "
              f"contextuelle** {c('ca')} pour copier des motifs lointains, puis les **convolutions à portes** {c('gated')} pour "
              f"les masques libres ; les **convolutions partielles** {c('pconv')} ne tiennent compte que des pixels valides. "
              f"LaMa {c('lama')} exploite des convolutions de Fourier pour un champ réceptif global, très efficace sur les "
              f"structures périodiques. Ces modèles sont déterministes : pour une même entrée, ils donnent une seule réponse.")
    H3("1.4.3. Inpainting pluraliste et modèles probabilistes")
    body(doc, f"L'**inpainting pluraliste** vise plusieurs complétions plausibles. Zheng et al. {c('pic')} utilisent un cadre "
              f"variationnel à deux chemins. Une autre famille modélise explicitement une loi de probabilité : les modèles "
              f"autorégressifs PixelRNN/PixelCNN {c('pixelrnn', 'pixelcnn')} génèrent une image élément par élément. Le "
              f"**VQ-VAE** {c('vqvae', 'vqvae2')} compresse l'image en une grille de codes discrets sur laquelle un PixelCNN "
              f"apprend la loi des codes, ce qui rend la génération bien plus rapide qu'au niveau des pixels. Peng et al. "
              f"{c('peng')} appliquent ce principe à l'inpainting divers avec un VQ-VAE hiérarchique. Plus récemment, les "
              f"transformeurs sur codes (VQGAN {c('vqgan')}, MaskGIT {c('maskgit')}) et les modèles de diffusion (RePaint "
              f"{c('repaint')}) atteignent une très grande qualité, au prix d'un coût de calcul élevé.")
    H3("1.4.4. Synthèse et positionnement")
    tab("Comparaison des grandes familles d'inpainting",
        ["Famille", "Exemples", "Diversité", "Grands trous", "Coût"],
        [["Diffusion / propagation", "Telea, Bertalmio", "non", "flou", "très faible"],
         ["Par exemples (patchs)", "Criminisi, PatchMatch", "faible", "moyen", "faible"],
         ["GAN déterministe", "GLCIC, DeepFill, LaMa", "non", "bon", "moyen"],
         ["Autorégressif sur codes", "VQ-VAE + PixelCNN", "**oui**", "moyen", "moyen"],
         ["Diffusion / transformeurs", "RePaint, MaskGIT", "oui", "très bon", "élevé"]],
        [3.8, 4.2, 2.2, 2.6, 2.6])
    body(doc, "Ce projet se place volontairement sur les trois premières lignes accessibles avec un GPU modeste : une "
              "**référence classique**, un **GAN déterministe** représentatif et un **modèle probabiliste VQ-VAE + PixelCNN**, "
              "qui permet de mesurer le gain réel de diversité et son coût en qualité et en temps.")

    # ======================= PARTIE 2
    part("Partie 2 : Données et méthodologie")
    H2("2.1. Jeu de données Moroccan Zellige")
    body(doc, f"Nous utilisons le jeu public **Moroccan Zellige** {c('data')} (licence DbCL-1.0), téléchargé automatiquement "
              f"avec `kagglehub`. Il contient {n_img} images JPEG de 256 × 256 pixels : {lb.get('zellige', 0)} zelliges "
              f"marocains et {lb.get('autre_motif', 0)} autres carreaux décoratifs, principalement des azulejos. Les deux "
              f"familles partagent des motifs géométriques répétitifs ; nous les gardons toutes pour disposer de plus "
              f"d'exemples d'entraînement. Le découpage d'origine du jeu est ignoré : les images sont redécoupées "
              f"aléatoirement (graine 42) en 70 / 15 / 15 %, et le résultat est enregistré dans `data/split.csv`.")
    figure(os.path.join(ASSETS, "donnees_exemples.png"), "Exemples d'images du jeu Moroccan Zellige", 15)
    tab("Découpage du jeu de données", ["Partie", "Images", "Rôle"],
        [["Entraînement", sp["train"], "apprentissage des modèles"],
         ["Validation", sp["val"], "choix des points de sauvegarde et de la température"],
         ["Test", sp["test"], f"évaluation finale ({S['n_eval']} images utilisées)"],
         ["**Total**", f"**{n_img}**", ""]], [4, 2.5, 9.5])
    H2("2.2. Prétraitement et augmentation")
    body(doc, "Chaque image est recadrée au carré, réduite en **128 × 128** pixels (compromis entre finesse du motif et "
              "coût de calcul) puis normalisée dans [-1, 1]. Pendant l'entraînement, des **rotations de 90°** et des "
              "**symétries** aléatoires sont appliquées : elles respectent la géométrie des zelliges, qui est invariante par "
              "ces transformations, et multiplient artificiellement le nombre d'exemples.")
    H2("2.3. Génération des zones manquantes")
    body(doc, "Les trous sont créés artificiellement par `src/masks.py`, ce qui permet de garder l'image intacte comme "
              "**vérité terrain**. Trois formes sont produites : un **carré** à position aléatoire (carreau tombé), un masque "
              "**irrégulier** formé de traits de pinceau épais (fissures, rayures) et un carré **central** (destruction du "
              "cœur du motif). Pendant l'entraînement, la forme et la taille (5 à 45 % de l'image) sont tirées au hasard. Au "
              "test, les masques sont **fixés par une graine** pour trois tailles, 10, 20 et 40 % : les trois méthodes sont "
              "évaluées exactement sur les mêmes trous.")
    figure(os.path.join(FIG, "masques.png"), "Les 3 formes et les 3 tailles de masques", 7)
    H2("2.4. Vue d'ensemble de la démarche")
    body(doc, "La figure suivante résume la chaîne de traitement commune aux trois méthodes : la même image et le même "
              "masque sont donnés à chaque méthode, qui produit une ou plusieurs propositions, puis toutes les sorties sont "
              "évaluées avec les mêmes métriques. Dans tous les cas, seuls les pixels du trou sont remplacés : le reste de "
              "l'image est recopié tel quel.")
    figure(os.path.join(ASSETS, "schema_pipeline.png"), "Chaîne de traitement commune aux trois méthodes", 15.5)
    H2("2.5. Méthode de référence : OpenCV Telea")
    body(doc, f"La méthode de Telea {c('telea')} remplit le trou de l'extérieur vers l'intérieur en propageant les couleurs "
              f"des pixels voisins, avec un rayon de voisinage de 5 pixels. Elle n'apprend rien, ne connaît pas les motifs et "
              f"donne une seule réponse. Elle sert de **point de comparaison** : un modèle génératif n'a d'intérêt que s'il "
              f"fait mieux qu'elle.")
    H2("2.6. GAN : générateur U-Net et discriminateur PatchGAN")
    body(doc, f"Le **générateur** est un U-Net {c('unet')} de {fr(S['params']['gan'], 2)} M de paramètres. Il reçoit 5 canaux : "
              f"l'image masquée (3), le masque (1) et un bruit gaussien limité au trou (1). L'encodeur réduit trois fois la "
              f"résolution ; au centre, quatre **convolutions dilatées** (taux 2, 4, 8, 1) élargissent le champ réceptif "
              f"{c('glcic')} pour que le réseau « voie » le motif autour d'un grand trou ; le décodeur remonte à 128 × 128 grâce "
              f"aux connexions de saut. Le **discriminateur** PatchGAN {c('pix2pix')} ({fr(1.25, 2)} M de paramètres) juge des "
              f"zones de l'image : vraies ou complétées ? Une **normalisation spectrale** {c('sn')} stabilise l'apprentissage.")
    figure(os.path.join(ASSETS, "schema_gan.png"), "Architecture du GAN d'inpainting", 15.5)
    body(doc, f"La perte du générateur combine une erreur **L1** pondérée (poids {fr(cfg['gan']['lambda_hole'], 0)} dans le trou, "
              f"{fr(cfg['gan']['lambda_valid'], 0)} ailleurs) et une **perte adversariale hinge** {c('hinge')} de poids "
              f"{fr(cfg['gan']['lambda_adv'], 1)}. La L1 garantit la fidélité des couleurs, la perte adversariale pousse vers "
              f"des textures nettes. Le bruit d'entrée doit en principe permettre plusieurs sorties ; nous verrons en partie 3 "
              f"que le générateur apprend en pratique à l'ignorer.")
    H2("2.7. VQ-VAE + PixelCNN conditionnel")
    H3("2.7.1. VQ-VAE : une image devient une grille de codes")
    body(doc, f"Le **VQ-VAE** {c('vqvae')} compresse l'image 128 × 128 en une grille **32 × 32 de codes discrets**. "
              f"L'encodeur produit un vecteur de dimension {cfg['vqvae']['embed_dim']} par case, remplacé par le plus proche "
              f"des **{cfg['vqvae']['codebook_size']} vecteurs** d'un dictionnaire appris. Le dictionnaire est mis à jour par "
              f"moyenne mobile exponentielle (décroissance {cfg['vqvae']['ema_decay']}) et les codes inutilisés sont "
              f"réinitialisés ; la perplexité finale vaut {fr(S['vq_ppl'], 0)}, ce qui signifie que presque tout le "
              f"dictionnaire est utilisé. Le décodeur reconstruit l'image à partir de la grille ; la perte combine l'erreur "
              f"de reconstruction et un terme d'engagement (β = {cfg['vqvae']['beta']}).")
    figure(os.path.join(FIG, "vqvae_reconstruction.png"), "Images originales et reconstructions du VQ-VAE", 12)
    H3("2.7.2. PixelCNN conditionnel : prédire les codes manquants")
    body(doc, f"Pour restaurer une image, celle-ci est encodée ; les codes touchés par le trou (zone élargie d'un code pour "
              f"écarter les codes contaminés au bord) sont remplacés par un jeton `[MASK]`. Un **Gated PixelCNN** "
              f"{c('pixelcnn')} de {cfg['pixelcnn']['layers']} couches, à piles verticale et horizontale, prédit alors les codes "
              f"manquants **un par un**, dans l'ordre de lecture, en tirant chaque code selon une loi de probabilité sur les "
              f"512 possibilités. Un PixelCNN classique ne voit que ce qui est au-dessus et à gauche : nous l'avons donc "
              f"**conditionné** par un réseau non causal, le *CondNet* (8 blocs résiduels à convolutions dilatées), qui lit "
              f"tous les codes connus, y compris ceux situés sous le trou. La perte d'entropie croisée n'est calculée que sur "
              f"les codes masqués.")
    figure(os.path.join(ASSETS, "schema_vqvae_pixelcnn.png"), "Restauration par VQ-VAE + PixelCNN conditionnel", 15.5)
    H3("2.7.3. Générer plusieurs propositions")
    body(doc, "Chaque code étant **tiré au sort**, quatre tirages donnent quatre grilles différentes, donc quatre "
              "restaurations différentes après décodage. La **température** T contrôle le compromis : une température "
              "basse concentre les tirages sur les codes les plus probables (plus fidèle, moins varié), une température "
              "élevée les disperse (plus varié, moins fidèle). Elle est choisie sur la validation (section 3.4).")
    H2("2.8. Protocole d'évaluation")
    tab("Métriques utilisées", ["Métrique", "Ce qu'elle mesure", "Sens"],
        [["PSNR du trou", "fidélité pixel à pixel, dans la zone restaurée seulement", "↑"],
         [f"SSIM {c('ssim')}", "similarité des structures (luminance, contraste) sur l'image", "↑"],
         [f"LPIPS {c('lpips')}", "distance perceptuelle par un réseau AlexNet, proche du jugement humain", "↓"],
         ["Diversité", "LPIPS moyen entre les 4 propositions d'une même image", "↑"],
         ["Coût", "temps pour 4 propositions, mémoire GPU, nombre de paramètres", "↓"]],
        [3.4, 11, 1.6])
    body(doc, f"L'évaluation porte sur {S['n_eval']} images de test × 3 formes × 3 tailles de masques, soit "
              f"{S['n_eval'] * 9} restaurations par méthode. La diversité est mesurée sur {cfg['eval']['diversity_images']} "
              f"images, car l'échantillonnage code par code du PixelCNN est lent. Le **LPIPS** est notre métrique principale : "
              f"le PSNR pénalise une texture nette mais décalée plus qu'un aplat flou, alors que l'œil humain préfère souvent "
              f"la première.")

    # ======================= PARTIE 3
    part("Partie 3 : Réalisation, résultats et discussion")
    H2("3.1. Environnement technique")
    tab("Outils et environnement", ["Élément", "Choix"],
        [["Langage, apprentissage", "Python 3.12, PyTorch (CUDA, Apple MPS ou CPU)"],
         ["Traitement d'image", "OpenCV, Pillow, scikit-image"],
         ["Métriques", "`lpips` (AlexNet), SSIM et PSNR"],
         ["Démonstration", "Gradio ; FastAPI + uvicorn avec une page HTML/JavaScript"],
         ["Matériel", "Apple M3 Pro (GPU MPS) ; compatible Google Colab / Kaggle (T4, 16 Go)"],
         ["Gestion de versions", "Git et GitHub, environnement virtuel `uv`"],
         ["Documents", "Notebooks Jupyter, python-docx (rapport), python-pptx et three.js (présentations)"]],
        [4.6, 11.4])
    H2("3.2. Architecture logicielle et organisation du dépôt")
    body(doc, "Le code est organisé en **modules réutilisables** dans `src/`, appelés à la fois par les scripts, par les "
              "notebooks et par les applications de démonstration. Tous les hyperparamètres sont regroupés dans un fichier "
              "unique, `configs/default.yaml` (annexe A). La classe `Inpainter` (`src/inpaint.py`) offre une interface "
              "commune aux trois méthodes : elle reçoit des images et des masques et renvoie *n* propositions.")
    tab("Rôle des modules de src/", ["Module", "Rôle"],
        [["`data.py`", "téléchargement, découpage 70/15/15, chargement et augmentations"],
         ["`masks.py`", "masques carrés, irréguliers et centraux, aléatoires ou fixés par graine"],
         ["`baseline.py`", "inpainting OpenCV Telea"],
         ["`vqvae.py`, `pixelcnn.py`, `gan.py`", "architectures des modèles"],
         ["`train.py`", "boucles d'entraînement, points de sauvegarde, journaux CSV"],
         ["`inpaint.py`", "interface commune `Inpainter` des trois méthodes"],
         ["`metrics.py`, `evaluate.py`", "métriques, évaluation complète, choix de la température, coût"],
         ["`figures.py`", "figures de résultats de `results/figures/`"]],
        [5.2, 10.8])
    H2("3.3. Entraînement des modèles")
    tab("Principaux hyperparamètres", ["Modèle", "Hyperparamètres"],
        [["VQ-VAE", f"{cfg['vqvae']['hidden']} canaux, {cfg['vqvae']['res_blocks']} blocs résiduels, K = {cfg['vqvae']['codebook_size']}, "
                    f"D = {cfg['vqvae']['embed_dim']}, lot {cfg['vqvae']['batch_size']}, lr {cfg['vqvae']['lr']}, {cfg['vqvae']['epochs']} époques"],
         ["PixelCNN", f"{cfg['pixelcnn']['channels']} canaux, {cfg['pixelcnn']['layers']} couches, CondNet {cfg['pixelcnn']['cond_channels']} canaux, "
                      f"lot {cfg['pixelcnn']['batch_size']}, lr {cfg['pixelcnn']['lr']} (one-cycle {c('onecycle')}), {cfg['pixelcnn']['epochs']} époques"],
         ["GAN", f"base {cfg['gan']['base']} canaux, lot {cfg['gan']['batch_size']}, lr G = lr D = {cfg['gan']['lr_g']}, "
                 f"{cfg['gan']['epochs']} époques, poids L1 {cfg['gan']['lambda_hole']:g}/{cfg['gan']['lambda_valid']:g}, adv. {cfg['gan']['lambda_adv']:g}"]],
        [2.8, 13.2])
    body(doc, f"Les trois modèles sont optimisés avec Adam {c('adam')}. Le VQ-VAE est entraîné en premier ; ses poids sont "
              f"ensuite figés pour entraîner le PixelCNN sur les grilles de codes. Le GAN est entraîné indépendamment. Pour "
              f"le VQ-VAE et le PixelCNN, le point de sauvegarde retenu est celui qui minimise l'erreur de validation. "
              f"L'ensemble tient en **{fr(S['train_minutes'], 0)} minutes** de calcul effectif.")
    tab("Résultats d'entraînement", ["Modèle", "Époques", "Durée", "Meilleure validation"],
        [["VQ-VAE", S["vq_epochs"], f"{fr(S['vq_minutes'], 0)} min", f"MSE {fr(S['vq_best_mse'], 4)} (≈ {fr(S['vq_psnr'], 1)} dB)"],
         ["PixelCNN conditionnel", S["pc_epochs"], f"{fr(S['pc_minutes'], 0)} min",
          f"NLL {fr(S['pc_best_nll'], 2)} ; {fr(S['pc_acc'] * 100, 1)} % de codes exacts"],
         ["GAN (G + D)", S["gan_epochs"], f"{fr(S['gan_minutes'], 0)} min", "L1 dans le trou (dernier point)"]],
        [4.4, 2, 2.2, 7.4])
    figure(os.path.join(FIG, "entrainement.png"), "Courbes de validation des trois modèles", 15)
    body(doc, f"Les courbes montrent une convergence régulière. Le VQ-VAE reconstruit fidèlement les images (environ "
              f"{fr(S['vq_psnr'], 1)} dB). Le PixelCNN ne retrouve le code exact que dans {fr(S['pc_acc'] * 100, 1)} % des cas : "
              f"c'est attendu pour une tâche à 512 classes où plusieurs codes voisins donnent un rendu proche, mais c'est aussi "
              f"la principale limite de la qualité finale.")
    H2("3.4. Choix de la température du PixelCNN")
    body(doc, T["temp"] + " Ce réglage est fait sur la validation, jamais sur le test, pour ne pas biaiser l'évaluation finale.")
    figure(os.path.join(FIG, "temperature.png"), "Compromis qualité / diversité selon la température (validation)", 6)

    H2("3.5. Résultats quantitatifs")
    rows, bold = [], set()
    for r in R:
        for col, key, hi in ((2, "psnr_hole", True), (3, "ssim", True), (4, "lpips", False), (5, "diversity_lpips", True)):
            vals = [g(m, r, key) for m in METHODS]
            bold.add((len(rows) + vals.index(max(vals) if hi else min(vals)), col))
        rows += [[LABEL[m], f"{int(r * 100)} %", fr(g(m, r, "psnr_hole"), 2), fr(g(m, r, "ssim"), 3),
                  fr(g(m, r, "lpips"), 3), fr(g(m, r, "diversity_lpips"), 3)] for m in METHODS]
    tab("Résultats sur le test selon la taille du trou (moyenne des 3 formes ; en gras, la meilleure valeur)",
        ["Méthode", "Trou", "PSNR trou (dB) ↑", "SSIM ↑", "LPIPS ↓", "Diversité ↑"], rows,
        [4.4, 1.4, 2.8, 1.9, 1.9, 2.2], bold_cells=bold)
    tab("Moyennes globales sur les 9 configurations de masques",
        ["Méthode", "PSNR trou (dB) ↑", "SSIM ↑", "LPIPS ↓", "Diversité ↑"],
        [[LABEL[m], fr(o.loc[m, "psnr_hole"], 2), fr(o.loc[m, "ssim"], 3), fr(o.loc[m, "lpips"], 3),
          fr(o.loc[m, "diversity_lpips"], 3)] for m in METHODS], [4.8, 3, 2.4, 2.4, 2.6])
    for k in ("lpips_small", "lpips_big", "psnr"):
        bullet(doc, T[k])
    H2("3.6. Analyse qualitative")
    figure(os.path.join(FIG, "comparaison.png"), "Restaurations des trois méthodes pour trois masques", 13)
    for v in VISUAL:
        bullet(doc, v)
    H2("3.7. Diversité des propositions")
    figure(os.path.join(FIG, "propositions.png"), "Quatre propositions du GAN et de VQ-VAE + PixelCNN", 10.5)
    body(doc, T["diversity"] + " Le générateur du GAN apprend à **ignorer le bruit** d'entrée : la perte L1 le pousse vers "
              "une seule réponse moyenne, phénomène connu sous le nom d'effondrement de mode. Le PixelCNN modélise au "
              "contraire une **loi de probabilité** sur les codes : chaque tirage donne une restauration différente, ce qui "
              "correspond au comportement demandé par le sujet.")
    figure(os.path.join(FIG, "diversite.png"), "Diversité des propositions selon la taille du trou", 11)
    body(doc, "La diversité de VQ-VAE + PixelCNN augmente avec la taille du trou : plus il manque d'information, plus le "
              "nombre de complétions plausibles est grand. C'est le comportement souhaité d'un modèle pluraliste.")
    H2("3.8. Effet de la taille et de la forme du trou")
    figure(os.path.join(FIG, "metriques_vs_taille.png"), "Évolution des métriques selon la taille du trou", 15)
    body(doc, T["size"])
    tab("LPIPS moyen selon la forme du masque (↓)", ["Forme", *[LABEL[m] for m in METHODS]],
        [[MASK_FR[k].capitalize(), *[fr(float(bm.loc[(m, k), "lpips"]), 3) for m in METHODS]]
         for k in ("square", "irregular", "central")], [4, 4, 4, 4])
    body(doc, MASK_COMMENT)
    H2("3.9. Coût de calcul")
    tab("Coût de calcul à l'inférence", ["Méthode", "Paramètres", "Temps pour 4 propositions", "Mémoire GPU (MPS)"],
        [[LABEL[m], f"{fr(S['params'][m], 2)} M" if S["params"][m] else "0",
          f"{fr(S['sec4'][m], 3 if S['sec4'][m] < 1 else 2)} s", f"{fr(S['mem'][m], 0)} Mo" if S["mem"][m] else "—"]
         for m in METHODS], [4.5, 3, 4.8, 3.7])
    body(doc, T["speed"] + " La mémoire indiquée est mesurée dans un processus neuf, pour ne pas compter le cache du GPU : "
              "les trois méthodes restent très loin de la limite de 12 Go, et l'entraînement lui-même tient dans quelques Go.")
    H2("3.10. Analyse des cas d'échec")
    figure(os.path.join(FIG, "echecs.png"), "Pires cas (LPIPS) de VQ-VAE + PixelCNN sur les trous de 40 %", 5.6)
    for v in FAILURES:
        bullet(doc, v)
    H2("3.11. Discussion et limites")
    body(doc, "Les résultats illustrent un **compromis fidélité / diversité**. Le GAN, entraîné surtout avec une perte L1, "
              "converge vers la complétion moyenne : elle est proche de l'original pixel à pixel (meilleur PSNR) mais floue "
              "et unique. VQ-VAE + PixelCNN échantillonne une loi : ses propositions sont nettes et variées mais leurs "
              "couleurs s'écartent davantage de l'original. Sur les grands blocs, où beaucoup de complétions sont possibles, "
              "la netteté l'emporte et il obtient le meilleur LPIPS.")
    for b in ("**Résolution** : en 128 × 128, chaque code couvre 4 × 4 pixels, ce qui limite les détails fins.",
              "**Taille du jeu** : 1 092 images d'entraînement suffisent à peine pour apprendre la loi de 1 024 codes.",
              "**Ordre de génération** : le PixelCNN génère ligne par ligne et ne voit pas la symétrie globale du motif.",
              "**Métriques** : aucune ne mesure la justesse géométrique d'un zellige ; un avis d'expert reste nécessaire.",
              "**Données hétérogènes** : les azulejos peuvent introduire des couleurs étrangères aux zelliges."):
        bullet(doc, b)

    # ======================= PARTIE 4
    part("Partie 4 : Démonstration, gestion de projet et éthique")
    H2("4.1. Application de démonstration")
    body(doc, "Deux interfaces répondent à l'exigence « charger une image, marquer une zone, obtenir 4 propositions ». "
              "L'application **Gradio** (`demo/app.py`) offre un éditeur avec pinceau et se lance aussi depuis la dernière "
              "cellule du notebook sur Colab. L'**API FastAPI** (`demo/api/`) sépare le service de calcul de l'interface : "
              "une page web envoie l'image et le masque, le serveur exécute les modèles et renvoie les propositions.")
    figure(os.path.join(ASSETS, "schema_api.png"), "Architecture de la démonstration FastAPI", 15.5)
    tab("Routes de l'API FastAPI", ["Route", "Rôle"],
        [["`GET /`", "page web de test (canevas, pinceau, masques automatiques, résultats)"],
         ["`GET /api/health`", "état du service, appareil de calcul, température utilisée"],
         ["`GET /api/methods`", "liste des méthodes disponibles"],
         ["`POST /api/mask`", "masque automatique (forme, taille, graine)"],
         ["`POST /api/inpaint`", "image + masque → *n* propositions (une méthode ou les trois) en PNG base64"],
         ["`GET /docs`", "documentation interactive générée automatiquement (OpenAPI)"]],
        [4.2, 11.8])
    body(doc, f"L'interface permet de peindre la zone abîmée au pinceau ou de générer un masque carré, irrégulier ou central, "
              f"de choisir une méthode ou de **comparer les trois côte à côte**, de régler le nombre de propositions et la "
              f"température. Un verrou empêche deux calculs simultanés sur le GPU. La figure {len(figs) + 1} montre une restauration d'un "
              f"masque central de 40 % : OpenCV étale les bords, le GAN donne quatre images presque identiques, "
              f"VQ-VAE + PixelCNN quatre propositions distinctes.")
    figure(os.path.join(ASSETS, "demo_fastapi.png"), "Interface FastAPI : comparaison des trois méthodes (masque central 40 %)", 14.5)
    H2("4.2. Reproductibilité")
    body(doc, "La reproductibilité est assurée à plusieurs niveaux : graine fixe (42) pour le découpage et les masques de "
              "test, configuration unique, journaux d'entraînement en CSV et notebook autonome `00_projet_complet.ipynb`. Ce "
              "notebook fonctionne sur Colab, Kaggle ou en local ; son paramètre `TRAIN = \"auto\"` n'entraîne que les modèles "
              "dont les poids sont absents, ce qui évite de recommencer un entraînement déjà fait.")
    rep = os.path.join(ROOT, "notebooks", "results", "metrics.csv")
    if os.path.exists(rep):
        d = pd.read_csv(rep).groupby("method")["lpips"].mean()
        body(doc, "Un **second entraînement complet**, lancé depuis le notebook, redonne des résultats très proches de "
                  "l'évaluation officielle (LPIPS moyen) : " + " ; ".join(
                      f"{LABEL[m]} {fr(o.loc[m, 'lpips'], 3)} → {fr(float(d[m]), 3)}" for m in METHODS if m in d.index)
                  + ". Les conclusions ne dépendent donc pas d'un entraînement particulier.")
    H2("4.3. Gestion du projet")
    H3("4.3.1. Démarche et phases")
    tab("Phases du projet et livrables", ["Phase", "Contenu", "Livrable"],
        [["1. Cadrage", "analyse du sujet, état de l'art, choix des méthodes", "cahier des charges"],
         ["2. Données", "téléchargement, découpage, augmentations, masques", "`src/data.py`, `src/masks.py`"],
         ["3. Référence", "OpenCV Telea et métriques", "`src/baseline.py`, `src/metrics.py`"],
         ["4. Modèles", "VQ-VAE, PixelCNN conditionnel, GAN", "`src/` et poids entraînés"],
         ["5. Évaluation", "9 configurations de masques, température, coût, figures", "`results/`"],
         ["6. Démonstration", "Gradio puis API FastAPI", "`demo/`"],
         ["7. Livrables", "notebooks, rapport, présentations, documentation", "dépôt GitHub complet"]],
        [3, 8, 5])
    H3("4.3.2. Répartition des tâches")
    tab("Répartition des tâches dans l'équipe", ["Membre", "Responsabilités principales"],
        [[TEAM[0], "coordination, VQ-VAE + PixelCNN, évaluation, rapport"],
         [TEAM[1], "données, masques, méthode OpenCV, métriques, notebooks"],
         [TEAM[2], "GAN, démonstrations Gradio et FastAPI, présentations"]],
        [5.2, 10.8])
    body(doc, "Le travail a été suivi avec **Git** : chaque étape (données, référence, modèles, évaluation, démonstration, "
              "livrables) a fait l'objet de commits séparés, ce qui donne un historique lisible et permet de revenir à "
              "n'importe quel état du projet.")
    H2("4.4. Réflexion éthique et licences")
    body(doc, "Une restauration par IA est une **hypothèse**, pas l'état d'origine de l'œuvre. Nous proposons donc plusieurs "
              "versions plutôt qu'une, nous montrons toujours l'image abîmée à côté, et toute image restaurée doit être "
              "signalée comme générée. Le modèle est un **outil d'aide** pour les experts et les maâlems, pas un remplaçant : "
              "la décision de restauration physique leur revient.")
    body(doc, f"Le jeu contient {round(100 * lb.get('autre_motif', 0) / sum(lb.values()))} % de carreaux non marocains : le "
              f"modèle peut importer des couleurs d'azulejos dans un zellige, et il ne distingue pas les styles régionaux (Fès, "
              f"Tétouan, Marrakech). Les données sont sous licence DbCL-1.0 et les bibliothèques utilisées sont libres ; les "
              f"détails figurent dans `docs/`.")

    # ======================= conclusion
    title("CONCLUSION GÉNÉRALE ET PERSPECTIVES")
    body(doc, "Ce projet a comparé trois façons de restaurer une zone manquante dans des carreaux de zellige : une méthode "
              "classique, un GAN et un modèle génératif en deux étages, VQ-VAE + PixelCNN. Toute la chaîne est reproductible "
              "— données publiques, masques fixés par graine, configuration unique, notebook autonome — et tient largement "
              "dans la contrainte des 12 Go de mémoire GPU.")
    body(doc, f"Sur {S['n_eval']} images de test et neuf configurations de masques, **le GAN obtient les meilleures moyennes** "
              f"(LPIPS {fr(o.loc['gan', 'lpips'], 3)}, SSIM {fr(o.loc['gan', 'ssim'], 3)}), devant VQ-VAE + PixelCNN (LPIPS "
              f"{fr(o.loc['vqvae_pixelcnn', 'lpips'], 3)}) et OpenCV ({fr(o.loc['opencv', 'lpips'], 3)}). VQ-VAE + PixelCNN "
              f"reprend l'avantage sur les grands trous en bloc et c'est **la seule méthode qui propose de vraies "
              f"alternatives** : sa diversité est environ {fr(div_ratio, 0)} fois celle du GAN. La taille du trou est le "
              f"facteur décisif : au-delà de 20 %, aucune méthode ne reconstruit la géométrie du motif, et les résultats "
              f"doivent être présentés comme des **hypothèses plausibles**.")
    body(doc, "Sur le plan personnel, ce projet nous a permis de mettre en œuvre de bout en bout un projet d'IA générative : "
              "préparation des données, conception et entraînement de modèles, évaluation rigoureuse, mise à disposition par "
              "une API et réflexion sur l'usage responsable de ces outils dans le domaine du patrimoine.")
    body(doc, "Plusieurs **perspectives** se dégagent :")
    for b in (f"remplacer le PixelCNN par un **transformeur masqué** (MaskGIT {c('maskgit')}), plus rapide et qui voit tout "
              f"le contexte à chaque étape ;",
              "**exploiter la symétrie** des zelliges (rotations, miroirs) dans l'architecture ou à l'échantillonnage ;",
              f"travailler en **256 × 256** avec un VQ-VAE hiérarchique {c('vqvae2', 'peng')} pour retrouver les détails fins ;",
              f"tester les **modèles de diffusion** (RePaint {c('repaint')}) avec un budget de calcul plus large ;",
              "enrichir le jeu avec des photographies de zelliges réels abîmés et faire **juger les propositions par des "
              "maâlems**."):
        bullet(doc, b)

    # ======================= bibliographie
    title("BIBLIOGRAPHIE")
    for i, ref in enumerate(REFS):
        q = doc.add_paragraph()
        q.paragraph_format.left_indent = Cm(0.9)
        q.paragraph_format.first_line_indent = Cm(-0.9)
        q.paragraph_format.space_after = Pt(5)
        q.alignment = WD_ALIGN_PARAGRAPH.LEFT
        rich(q, f"[{i + 1}]\u00a0\u00a0{ref}", size=10.5)

    # ======================= annexes
    title("ANNEXES")
    H2("Annexe A. Fichier de configuration configs/default.yaml")
    code_block(doc, open(os.path.join(ROOT, "configs", "default.yaml")).read())
    H2("Annexe B. Résultats détaillés par forme et taille de trou", new_page=True)
    agg = S["agg"].sort_values(["mask", "ratio", "method"])
    tab("Résultats détaillés sur le test (27 configurations)",
        ["Forme", "Trou", "Méthode", "PSNR trou", "SSIM", "LPIPS", "Diversité"],
        [[MASK_FR[r.mask], f"{int(r.ratio * 100)} %", LABEL[r.method], fr(r.psnr_hole, 2), fr(r.ssim, 3), fr(r.lpips, 3),
          fr(r.diversity_lpips, 3)] for r in agg.itertuples()],
        [2.3, 1.4, 4.2, 2.2, 1.8, 1.8, 2.3])
    for row in doc.tables[-1].rows:  # 27 lignes : police réduite pour tenir sur une page
        for cell in row.cells:
            for par in cell.paragraphs:
                par.paragraph_format.space_after = Pt(0)
                for run in par.runs:
                    run.font.size = Pt(9.5)
    H2("Annexe C. Commandes de reproduction", new_page=True)
    code_block(doc, """# installation
uv venv && source .venv/bin/activate && uv pip install -r requirements.txt
python data/download.py                  # téléchargement du jeu Moroccan Zellige
# entraînement (ou TRAIN="auto" dans notebooks/00_projet_complet.ipynb)
python -m src.train --model all          # VQ-VAE → PixelCNN, puis GAN
# évaluation complète, figures et coût
python -m src.evaluate                   # découpage, température, métriques, figures
python scripts/measure_efficiency.py
# démonstrations
python demo/app.py                       # Gradio
uvicorn demo.api.main:app --port 8000    # FastAPI : http://localhost:8000
# documents
python report/build_report.py""", 8.8)
    H2("Annexe D. Organisation du dépôt GitHub")
    code_block(doc, """Restaurer-le-patrimoine-par-inpainting-/
├── README.md            installation, commandes, résultats
├── configs/default.yaml tous les hyperparamètres
├── data/                téléchargement, fiche des données, split.csv
├── src/                 données, masques, modèles, entraînement, évaluation
├── scripts/             génération des notebooks, synthèse, mesure du coût
├── notebooks/           00_projet_complet (autonome), 01 → 05
├── results/             figures, métriques CSV, journaux d'entraînement
├── demo/                app.py (Gradio) · api/ (FastAPI + page web)
├── report/              rapport complet et version courte
├── présentation/        soutenance web 3D et PowerPoint
└── docs/                licences, fiche du modèle, éthique""", 8.8)
    return doc, figs, tabs, heads, front


def find_pages(pdf, figs, tabs, heads, front):
    doc = fitz.open(pdf)
    norm = lambda s: re.sub(r"\s+", " ", s).strip()
    text = [norm(p.get_text()) for p in doc]
    starts = [re.sub(r"^\d+\s+", "", t) for t in text]
    first = lambda pref, lo=0: next((i for i in range(lo, len(starts)) if starts[i].startswith(pref)), None)
    front_page = {t: (first(t) or 0) + 1 for t in front}
    body0 = first("INTRODUCTION GÉNÉRALE", first("TABLE DES MATIÈRES") + 1)

    def locate(needle):
        return next((pi + 1 for pi in range(body0, len(text)) if needle in text[pi]), "")

    fig = {i + 1: locate(f"Figure {i + 1} . {norm(cap)[:25]}") for i, cap in enumerate(figs)}
    tab = {i + 1: locate(f"Tableau {i + 1} . {norm(cap)[:25]}") for i, cap in enumerate(tabs)}
    head = {}
    for lvl, h in heads:
        if lvl == 0 and not h.startswith("Partie"):
            head[h] = (first(h, body0) or 0) + 1
        else:
            head[h] = locate(norm(h))
    return {"fig": fig, "tab": tab, "head": head, "front_page": front_page}, len(doc)


def main():
    make_figures()
    S = load()
    doc, figs, tabs, heads, front = build(S, {})
    doc.save(OUT_DOCX)
    pdf = to_pdf(OUT_DOCX)
    for _ in range(2):
        found, n = find_pages(pdf, figs, tabs, heads, front)
        doc, figs, tabs, heads, front = build(S, {"figs": figs, "tabs": tabs, "heads": heads, "front": front, **found})
        doc.save(OUT_DOCX)
        pdf = to_pdf(OUT_DOCX)
    found, n = find_pages(pdf, figs, tabs, heads, front)
    print(f"{OUT_DOCX}\n{pdf}\n{n} pages, {len(figs)} figures, {len(tabs)} tableaux")


if __name__ == "__main__":
    main()
