"""Génère le rapport (DOCX + PDF) dans le style du compte rendu EMSI.
Les chiffres viennent de results/ via scripts/summary.py.
Version courte (6-8 pages demandées par le sujet). Usage : python report/build_report_court.py"""
import os
import re
import subprocess
import sys

import fitz
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from summary import LABEL, MASK_FR, METHODS, fr, load  # noqa: E402
from report_text import CONCLUSION, FAILURES, MASK_COMMENT, VISUAL  # noqa: E402

FIG = os.path.join(ROOT, "results", "figures")
ASSETS = os.path.join(HERE, "assets")
OUT_DOCX = os.path.join(HERE, "rapport_court_inpainting_zellige.docx")

SLATE = RGBColor(0x31, 0x3D, 0x4F)
NAVY = RGBColor(0x1F, 0x38, 0x63)
CAPTION = RGBColor(0x2E, 0x74, 0xB5)
HEAD_FONT, BODY_FONT, CODE_FONT = "Cambria", "Times New Roman", "Courier New"


def set_font(run, name=BODY_FONT, size=11.5, bold=None, italic=None, color=None):
    run.font.name = name
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def md(text):
    return re.sub(r"</?b>", "**", text)


def rich(par, text, size=11.5, base_bold=False):
    """Mini-markdown : **gras**, `code`, *italique*."""
    for tok in re.split(r"(\*\*.+?\*\*|`.+?`|\*[^*]+?\*)", md(text)):
        if not tok:
            continue
        if tok.startswith("**"):
            set_font(par.add_run(tok[2:-2]), size=size, bold=True)
        elif tok.startswith("`"):
            set_font(par.add_run(tok[1:-1]), CODE_FONT, size * 0.84, color=NAVY, bold=base_bold)
        elif tok.startswith("*") and len(tok) > 2:
            set_font(par.add_run(tok[1:-1]), size=size, italic=True)
        else:
            set_font(par.add_run(tok), size=size, bold=base_bold)
    return par


def body(doc, text, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.4
    return rich(p, text)


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.35
    return rich(p, text)


def bottom_rule(par, color="555555", size=6):
    par._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{size}" w:space="14" w:color="{color}"/></w:pBdr>'))


def page_title(doc, text, new_page=True):
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.page_break_before = new_page
    if not new_page:
        p.paragraph_format.space_before = Pt(18)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(text), HEAD_FONT, 16, bold=True, color=RGBColor(0, 0, 0))
    p.paragraph_format.space_after = Pt(22)
    bottom_rule(p)
    return p


def heading(doc, text, level=2):
    p = doc.add_paragraph(style=f"Heading {level}")
    set_font(p.add_run(text), HEAD_FONT, 12.5 if level == 2 else 11.5, bold=True, color=RGBColor(0, 0, 0))
    p.paragraph_format.space_before = Pt(12 if level == 2 else 8)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    return p


class Figures:
    def __init__(self):
        self.items = []

    def add(self, doc, path, caption, width_cm=15.5):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(6)
        p.add_run().add_picture(path, width=Cm(width_cm))
        self.items.append(caption)
        c = doc.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.space_after = Pt(10)
        set_font(c.add_run(f"Figure {len(self.items)} . {caption}"), size=10.5, italic=True, color=CAPTION)


def shade(cell, hex_fill):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{hex_fill}"/>'))


def borders(tbl, color="A6A6A6", sides=("top", "left", "bottom", "right", "insideH", "insideV"), sz=4):
    tbl.tblPr.append(parse_xml(f'<w:tblBorders {nsdecls("w")}>' + "".join(
        f'<w:{b} w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>' for b in sides) + "</w:tblBorders>"))


def table(doc, header, rows, widths=None, bold_cells=()):
    t = doc.add_table(rows=1, cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t._tbl)
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]
        shade(cell, "DCE6F1")
        set_font(cell.paragraphs[0].add_run(h), size=10.5, bold=True, color=NAVY)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci, v in enumerate(row):
            rich(cells[ci].paragraphs[0], str(v), size=10.5, base_bold=(ri, ci) in bold_cells)
    if widths:
        t.autofit = False
        for ci, w in enumerate(widths):
            t.columns[ci].width = Cm(w)
        for row in t.rows:
            for ci, w in enumerate(widths):
                row.cells[ci].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def float_picture(par, path, x, y, w, h, behind=False):
    """Image positionnée par rapport à la page (en points), comme la page de garde de l'exemple."""
    inline = par.add_run().add_picture(path, width=Pt(w), height=Pt(h))._inline
    extent, docPr, graphic = inline.find(qn("wp:extent")), inline.find(qn("wp:docPr")), inline.find(qn("a:graphic"))
    anchor = parse_xml(
        f'<wp:anchor {nsdecls("wp", "a", "pic", "r")} distT="0" distB="0" distL="0" distR="0" simplePos="0" '
        f'relativeHeight="{251658240 + int(x)}" behindDoc="{1 if behind else 0}" locked="0" layoutInCell="1" allowOverlap="1">'
        f'<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="page"><wp:posOffset>{int(Pt(x))}</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="page"><wp:posOffset>{int(Pt(y))}</wp:posOffset></wp:positionV></wp:anchor>')
    for el in (extent, parse_xml(f'<wp:effectExtent {nsdecls("wp")} l="0" t="0" r="0" b="0"/>'),
               parse_xml(f'<wp:wrapNone {nsdecls("wp")}/>'), docPr,
               parse_xml(f'<wp:cNvGraphicFramePr {nsdecls("wp")}/>'), graphic):
        anchor.append(el)
    inline.getparent().replace(inline, anchor)


def page_number_footer(section):
    """Numéro de page encadré en bas à droite, absent de la page de garde."""
    section.different_first_page_header_footer = True
    ft = section.footer
    t = ft.add_table(1, 1, Cm(0.85))
    t.alignment = WD_TABLE_ALIGNMENT.RIGHT
    borders(t._tbl, "000000", ("top", "left", "bottom", "right"), 6)
    cell = t.rows[0].cells[0]
    cell.width = Cm(0.85)
    cp = cell.paragraphs[0]
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cp.add_run()
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = txt
        r._r.append(el)
    set_font(r, size=9)


def toc_line(doc, text, page, indent=0.0):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(indent)
    p.paragraph_format.space_after = Pt(7)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(16.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    set_font(p.add_run(f"{text}\t{page}"), size=11)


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
    figs, heads = Figures(), []

    def H1(text, new_page=False):
        heads.append((0, text)); page_title(doc, text, new_page)

    def H2(text):
        heads.append((1, text)); heading(doc, text, 2)

    # ---------- page de garde
    p = doc.add_paragraph()
    green, red = os.path.join(ASSETS, "_green.png"), os.path.join(ASSETS, "_red.png")
    Image.new("RGB", (8, 280), (0, 176, 80)).save(green)
    Image.new("RGB", (8, 8), (165, 0, 33)).save(red)
    float_picture(p, green, 33.64, 36.63, 20.19, 712.45, behind=True)
    float_picture(p, red, 33.64, 751.33, 20.19, 20.19, behind=True)
    float_picture(p, os.path.join(ASSETS, "logo_emsi.png"), 79.24, 53.83, 221.29, 47.85)
    float_picture(p, os.path.join(ASSETS, "logo_honoris.png"), 420.14, 53.83, 122.6, 47.85)

    def cover_line(text, size, space_before=0, sup=None):
        q = doc.add_paragraph()
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.paragraph_format.space_before = Pt(space_before)
        q.paragraph_format.space_after = Pt(10)
        set_font(q.add_run(text), HEAD_FONT, size, bold=True, color=SLATE)
        if sup:
            r = q.add_run(sup[0]); set_font(r, HEAD_FONT, size * .8, bold=True, color=SLATE); r.font.superscript = True
            set_font(q.add_run(sup[1]), HEAD_FONT, size, bold=True, color=SLATE)
        return q

    cover_line("Rapport de projet : Restaurer le", 21, 190).paragraph_format.space_after = Pt(0)
    cover_line("patrimoine par inpainting", 21)
    cover_line("IA Générative Visuelle", 14, 8)
    cover_line("5", 14, sup=("ème", " année"))
    cover_line("Projet 1 – Zelliges marocains", 13).paragraph_format.space_after = Pt(2)
    hr = doc.add_paragraph()
    hr.paragraph_format.left_indent = Cm(4.6); hr.paragraph_format.right_indent = Cm(4.6)
    bottom_rule(hr, "000000", 6)

    def left(text, size=13, bold=False, color=None, before=0, after=2):
        q = doc.add_paragraph()
        q.paragraph_format.left_indent = Cm(0.9)
        q.paragraph_format.space_before = Pt(before)
        q.paragraph_format.space_after = Pt(after)
        set_font(q.add_run(text), HEAD_FONT if bold else BODY_FONT, size, bold=bold, color=color)

    left("Réalisé par :", bold=True, color=NAVY, before=110, after=4)
    for name in ("Alae Lahbichi", "Haythame Benladoul", "Mohamed Rayan Souleimani"):
        left(name)
    left("Encadré par :", bold=True, color=NAVY, before=14, after=4)
    left("Mohammed El Hassouni")
    q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER; q.paragraph_format.space_before = Pt(64)
    set_font(q.add_run("Année Universitaire : 2026-2027"), HEAD_FONT, 13, bold=True, color=NAVY)

    # ---------- listes (numéros de page remplis aux passages suivants)
    page_title(doc, "LISTE DES FIGURES")
    for i, cap in enumerate(pages.get("figs_caps", [])):
        toc_line(doc, f"Figure {i + 1} . {cap}", pages.get("fig", {}).get(i + 1, ""))
    page_title(doc, "TABLE DES MATIÈRES")
    toc_line(doc, "LISTE DES FIGURES", pages.get("lists", (2, 3))[0])
    toc_line(doc, "TABLE DES MATIÈRES", pages.get("lists", (2, 3))[1])
    for lvl, text in pages.get("heads", []):
        toc_line(doc, text, pages.get("head", {}).get(text, ""), indent=0.6 * lvl)

    br, R, T, lb, sp = S["by_ratio"], S["ratios"], S["text"], S["labels"], S["split"]
    g = lambda m, r, k: float(br.loc[(m, r), k])

    # ---------- introduction
    H1("INTRODUCTION GÉNÉRALE", new_page=True)
    body(doc, "Les zelliges, mosaïques de céramique émaillée emblématiques de l'architecture marocaine, et les manuscrits anciens "
              "se dégradent avec le temps : carreaux tombés, taches, fissures. L'**inpainting** consiste à reconstruire "
              "automatiquement la partie manquante d'une image à partir de ce qui reste visible.")
    body(doc, "Pour un motif de patrimoine, il n'existe pas une seule bonne réponse : plusieurs complétions sont plausibles. "
              "Notre objectif est donc un modèle qui reçoit une image abîmée et **propose plusieurs façons cohérentes** de "
              "compléter la zone manquante. Conformément au sujet, nous comparons trois approches de complexité croissante : "
              "une méthode classique sans apprentissage (**OpenCV Telea**), un **GAN** et une méthode probabiliste "
              "**VQ-VAE + PixelCNN**, puis nous étudions l'effet de la taille de la zone manquante.")
    body(doc, "Tout le projet tient sur un GPU de moins de 12 Go (Google Colab, Kaggle ou Apple M3 Pro). Ce rapport présente "
              "les données (partie 1), les trois méthodes (partie 2), le protocole d'entraînement et d'évaluation (partie 3), "
              "les résultats chiffrés et visuels (partie 4), puis la démonstration, le dépôt et la réflexion éthique (partie 5).")

    # ---------- 1. Données
    H1("1. Données et préparation")
    H2("1.1. Jeu de données Moroccan Zellige")
    body(doc, f"Nous utilisons le jeu **Moroccan Zellige** de Kaggle (licence DbCL-1.0) : {sum(sp.values())} images JPEG de "
              f"256 × 256 pixels, dont {lb.get('zellige', 0)} zelliges marocains et {lb.get('autre_motif', 0)} autres carreaux "
              f"décoratifs (surtout des azulejos). Les deux familles sont des motifs géométriques répétitifs : nous les gardons "
              f"toutes. Les images sont recadrées au carré, réduites en **128 × 128**, puis redécoupées aléatoirement "
              f"(graine 42) en 70 / 15 / 15 %. Le découpage est enregistré dans `data/split.csv` pour être reproductible.")
    table(doc, ["Partie", "Images", "Rôle"],
          [["Entraînement", sp["train"], "apprentissage des modèles"],
           ["Validation", sp["val"], "choix des points de sauvegarde et de la température"],
           ["Test", sp["test"], f"évaluation finale ({S['n_eval']} images utilisées)"]], [4, 2.5, 8.5])
    H2("1.2. Création des zones manquantes")
    body(doc, "Les zones manquantes sont créées artificiellement par `src/masks.py`, ce qui permet de garder l'image d'origine "
              "comme référence. Trois formes sont générées — **carré** à position aléatoire, **irrégulier** (traits de pinceau) "
              "et **central** — pour trois tailles : **10 %, 20 % et 40 %** de l'image. Pendant l'entraînement, la forme et la "
              "taille (5 à 45 %) sont tirées au hasard à chaque image, avec rotations et symétries aléatoires. Au test, les "
              "masques sont **fixés par une graine** : les trois méthodes sont évaluées exactement sur les mêmes trous.")
    figs.add(doc, os.path.join(FIG, "masques.png"), "Les 3 formes et les 3 tailles de masques", 6.5)

    # ---------- 2. Méthodes
    H1("2. Méthodes")
    H2("2.1. Méthode simple : OpenCV Telea")
    body(doc, "La méthode de Telea (2004) remplit le trou de l'extérieur vers l'intérieur en propageant les couleurs des pixels "
              "voisins (« fast marching »). Elle n'apprend rien, ne connaît pas les motifs et donne une seule réponse. Elle sert "
              "de **point de comparaison** : un modèle génératif doit faire mieux qu'elle pour être utile.")
    H2("2.2. GAN : générateur U-Net et discriminateur PatchGAN")
    body(doc, f"Le **générateur** est un U-Net ({fr(S['params']['gan'], 1)} M paramètres) qui reçoit l'image masquée, le masque et "
              f"un bruit aléatoire dans le trou. Quatre convolutions dilatées (taux 2, 4, 8, 1) au centre élargissent son champ de "
              f"vision pour qu'il voie le motif autour du trou. Le **discriminateur** PatchGAN juge chaque zone de l'image : "
              f"vraie ou complétée ? La perte combine une **erreur L1** (poids 6 dans le trou, 1 ailleurs) et une **perte "
              f"adversariale** hinge (poids 0,1), avec normalisation spectrale du discriminateur pour stabiliser l'apprentissage.")
    H2("2.3. VQ-VAE + PixelCNN conditionnel")
    body(doc, f"Le **VQ-VAE** compresse l'image 128 × 128 en une grille **32 × 32 de codes discrets** : chaque code est l'indice "
              f"d'un vecteur dans un dictionnaire de **512** vecteurs appris. Le dictionnaire est mis à jour par moyenne mobile "
              f"exponentielle et les codes inutilisés sont réinitialisés ; la perplexité finale vaut {fr(S['vq_ppl'], 0)}, "
              f"donc presque tout le dictionnaire sert. Le décodeur reconstruit l'image à partir de la grille de codes.")
    figs.add(doc, os.path.join(FIG, "vqvae_reconstruction.png"), "Images originales et reconstructions du VQ-VAE", 12)
    body(doc, "Pour l'inpainting, l'image abîmée est encodée ; les codes touchés par le trou (zone élargie d'un code pour écarter "
              "les codes contaminés au bord) sont remplacés par un jeton `[MASK]`. Le **PixelCNN** (Gated PixelCNN à piles "
              "verticale et horizontale, 12 couches) prédit alors les codes manquants **un par un**, ligne par ligne, en tirant "
              "chaque code selon une loi de probabilité sur les 512 possibilités. Un PixelCNN classique ne voit que ce qui est "
              "au-dessus et à gauche : nous l'avons donc **conditionné** par un réseau non causal (8 blocs à convolutions "
              "dilatées) qui lit tous les codes connus, y compris ceux situés sous le trou. Chaque code étant tiré au sort, "
              "**quatre tirages donnent quatre propositions différentes**. Le décodeur produit ensuite l'image, dont seuls les "
              "pixels du trou sont gardés.")
    vq_params = S["params"]["vqvae_pixelcnn"]
    table(doc, ["Modèle", "Époques", "Durée", "Meilleure validation"],
          [["VQ-VAE", S["vq_epochs"], f"{fr(S['vq_minutes'], 0)} min", f"MSE {fr(S['vq_best_mse'], 4)} (≈ {fr(S['vq_psnr'], 1)} dB)"],
           ["PixelCNN conditionnel", S["pc_epochs"], f"{fr(S['pc_minutes'], 0)} min",
            f"NLL {fr(S['pc_best_nll'], 2)} ; {fr(S['pc_acc'] * 100, 1)} % de codes exacts"],
           ["GAN (G + D)", S["gan_epochs"], f"{fr(S['gan_minutes'], 0)} min", "L1 dans le trou (dernier point)"]],
          [4.4, 2, 2.2, 7])

    # ---------- 3. Protocole
    H1("3. Entraînement et protocole d'évaluation")
    H2("3.1. Entraînement")
    body(doc, f"Les trois modèles sont entraînés avec Adam (lots de 32 images, 16 pour le GAN) sur un GPU Apple M3 Pro, en "
              f"**{fr(S['train_minutes'], 0)} minutes au total** ; VQ-VAE + PixelCNN totalisent {fr(vq_params, 1)} M paramètres. "
              f"Pour le VQ-VAE et le PixelCNN, le point de sauvegarde retenu minimise l'erreur de validation. Le PixelCNN utilise "
              f"un taux d'apprentissage « one-cycle » et sa perte n'est calculée que sur les codes masqués.")
    figs.add(doc, os.path.join(FIG, "entrainement.png"), "Courbes de validation des trois modèles", 15)
    H2("3.2. Métriques")
    bullet(doc, "**PSNR du trou** : fidélité pixel à pixel, mesurée seulement dans la zone restaurée (plus haut = mieux).")
    bullet(doc, "**SSIM** : similarité des structures sur l'image entière (plus haut = mieux).")
    bullet(doc, "**LPIPS** : distance perceptuelle calculée par un réseau AlexNet pré-entraîné, proche du jugement humain (plus bas = mieux).")
    bullet(doc, "**Diversité** : LPIPS moyen entre les 4 propositions d'une même image (plus haut = plus de variété).")
    bullet(doc, "**Coût** : temps pour 4 propositions, mémoire GPU, nombre de paramètres.")
    body(doc, f"L'évaluation porte sur {S['n_eval']} images de test × 3 formes × 3 tailles de masque ; la diversité est mesurée sur "
              f"24 images, car l'échantillonnage code par code du PixelCNN est lent.")
    H2("3.3. Choix de la température du PixelCNN")
    body(doc, T["temp"] + " Ce réglage est fait sur la validation, jamais sur le test.")
    figs.add(doc, os.path.join(FIG, "temperature.png"), "Compromis qualité / diversité selon la température (validation)", 5.6)

    # ---------- 4. Résultats
    H1("4. Résultats")
    H2("4.1. Résultats chiffrés")
    rows, bold = [], set()
    for r in R:
        for col, key, hi in ((2, "psnr_hole", True), (3, "ssim", True), (4, "lpips", False), (5, "diversity_lpips", True)):
            vals = [g(m, r, key) for m in METHODS]
            bold.add((len(rows) + vals.index(max(vals) if hi else min(vals)), col))
        rows += [[LABEL[m], f"{int(r * 100)} %", fr(g(m, r, "psnr_hole"), 2), fr(g(m, r, "ssim"), 3),
                  fr(g(m, r, "lpips"), 3), fr(g(m, r, "diversity_lpips"), 3)] for m in METHODS]
    table(doc, ["Méthode", "Trou", "PSNR trou (dB) ↑", "SSIM ↑", "LPIPS ↓", "Diversité ↑"], rows,
          [4.4, 1.4, 2.8, 1.9, 1.9, 2.2], bold_cells=bold)
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(c.add_run("Moyenne sur les 3 formes de masque ; en gras, la meilleure valeur pour chaque taille."),
             size=10, italic=True, color=CAPTION)
    for k in ("lpips_small", "lpips_big", "psnr"):
        bullet(doc, T[k])
    H2("4.2. Comparaison visuelle")
    figs.add(doc, os.path.join(FIG, "comparaison.png"), "Restaurations des trois méthodes pour trois masques", 13)
    for v in VISUAL:
        bullet(doc, v)
    H2("4.3. Plusieurs propositions par image")
    figs.add(doc, os.path.join(FIG, "propositions.png"), "Quatre propositions du GAN et de VQ-VAE + PixelCNN", 10.5)
    body(doc, T["diversity"] + " Le générateur du GAN apprend à **ignorer le bruit** d'entrée : la perte L1 le pousse vers une "
              "seule réponse moyenne. Le PixelCNN modélise une **loi de probabilité** sur les codes : chaque tirage donne une "
              "restauration différente, ce qui correspond au comportement demandé par le sujet.")
    H2("4.4. Effet de la taille de la zone manquante")
    figs.add(doc, os.path.join(FIG, "metriques_vs_taille.png"), "Évolution des métriques selon la taille du trou", 15)
    body(doc, T["size"])
    bm = S["by_mask"]
    body(doc, "LPIPS moyen selon la forme du masque — " + " ; ".join(
        f"{MASK_FR[k]} : {fr(float(bm.loc[('opencv', k), 'lpips']), 3)} (OpenCV), {fr(float(bm.loc[('gan', k), 'lpips']), 3)} "
        f"(GAN), {fr(float(bm.loc[('vqvae_pixelcnn', k), 'lpips']), 3)} (VQ-VAE + PixelCNN)"
        for k in ("square", "irregular", "central")) + ". " + MASK_COMMENT)
    H2("4.5. Coût de calcul")
    table(doc, ["Méthode", "Paramètres", "Temps pour 4 propositions", "Mémoire GPU (MPS)"],
          [[LABEL[m], f"{fr(S['params'][m], 1)} M" if S["params"][m] else "0",
            f"{fr(S['sec4'][m], 3 if S['sec4'][m] < 1 else 1)} s", f"{fr(S['mem'][m], 0)} Mo" if S["mem"][m] else "—"]
           for m in METHODS], [4.5, 3, 4.5, 3.5])
    body(doc, T["speed"] + " La mémoire indiquée est celle réservée par le pilote GPU : les trois méthodes restent très loin "
              "de la limite de 12 Go.")
    H2("4.6. Cas d'échec")
    figs.add(doc, os.path.join(FIG, "echecs.png"), "Pires cas (LPIPS) de VQ-VAE + PixelCNN sur les trous de 40 %", 5.4)
    for v in FAILURES:
        bullet(doc, v)

    # ---------- 5. Démo, dépôt, éthique
    H1("5. Démonstration, dépôt et éthique")
    H2("5.1. Démonstration interactive")
    body(doc, "L'application Gradio (`demo/app.py`) permet de charger une image, de **peindre au pinceau** la zone abîmée, de "
              "choisir la méthode et d'obtenir **quatre propositions**. Elle se lance avec `python demo/app.py`, ou depuis la "
              "dernière cellule du notebook sur Colab (lien public temporaire). Une **API FastAPI** (`demo/api/`) offre le même service "
              "avec une interface web : masques automatiques (carré, irrégulier, central), comparaison des trois méthodes côte à "
              "côte, réglage de la température ; elle se lance avec `uvicorn demo.api.main:app` et documente ses routes sur `/docs`.")
    H2("5.2. Organisation du dépôt GitHub")
    body(doc, "Le dépôt suit l'organisation demandée : `README.md` (installation, commandes, résultats), `notebooks/` "
              "(`00_projet_complet` autonome, puis 01 données → 05 démo), `src/` (masques, données, modèles, entraînement, "
              "évaluation, figures), `configs/default.yaml` (tous les hyperparamètres), `data/` (téléchargement, fiche des "
              "données, découpage), `results/` (figures, métriques CSV, journaux), `demo/` (Gradio et FastAPI), `report/` et "
              "`docs/` (licences, fiche du modèle, éthique).")
    H2("5.3. Réflexion éthique")
    body(doc, "Une restauration par IA est une **hypothèse**, pas l'état d'origine de l'œuvre. Nous proposons donc plusieurs "
              "versions plutôt qu'une, nous montrons toujours l'image abîmée, et toute image restaurée doit être signalée comme "
              "générée. Le modèle est un outil d'aide pour les experts et les maâlems, pas un remplaçant. Le jeu contient "
              f"{round(100 * lb.get('autre_motif', 0) / sum(lb.values()))} % de carreaux non marocains : le modèle peut importer "
              "des couleurs d'azulejos dans un zellige, et il ne distingue pas les styles régionaux (Fès, Tétouan, Marrakech).")

    # ---------- conclusion
    H1("CONCLUSION GÉNÉRALE")
    for ptxt in CONCLUSION(S):
        body(doc, ptxt)
    return doc, figs.items, heads


def to_pdf(docx_path):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", HERE, docx_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return docx_path.replace(".docx", ".pdf")


def find_pages(pdf, captions, heads):
    doc = fitz.open(pdf)
    norm = lambda s: re.sub(r"\s+", " ", s)
    text = [norm(p.get_text()) for p in doc]
    fig, head = {}, {}
    lof = next(i for i, t in enumerate(text) if "LISTE DES FIGURES" in t)
    toc = next(i for i, t in enumerate(text) if "TABLE DES MATIÈRES" in t and i > lof)
    start = toc + 1
    while start < len(text) and "INTRODUCTION GÉNÉRALE" not in text[start]:
        start += 1  # la table peut tenir sur plusieurs pages
    for i, cap in enumerate(captions):
        for pi in range(start, len(text)):
            if f"Figure {i + 1} . {norm(cap)[:20]}" in text[pi]:
                fig[i + 1] = pi + 1
                break
    for _, h in heads:
        for pi in range(start, len(text)):
            if norm(h) in text[pi]:
                head[h] = pi + 1
                break
    return fig, head, len(doc), (lof + 1, toc + 1)


def main():
    S = load()
    doc, caps, heads = build(S, {})
    doc.save(OUT_DOCX)
    pdf = to_pdf(OUT_DOCX)
    for _ in range(2):
        fig, head, n, lists = find_pages(pdf, caps, heads)
        doc, caps, heads = build(S, {"figs_caps": caps, "heads": heads, "fig": fig, "head": head, "lists": lists})
        doc.save(OUT_DOCX)
        pdf = to_pdf(OUT_DOCX)
    print(f"{OUT_DOCX}\n{pdf}\n{n} pages")


if __name__ == "__main__":
    main()
