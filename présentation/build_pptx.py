"""Présentation PowerPoint (sans animation), même contenu que la version web.
Usage : python présentation/build_pptx.py  (après présentation/build.py)"""
import os
import re
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "report"))
from summary import LABEL, METHODS, fr, load  # noqa: E402
from report_text import SLIDE_VISUAL, TAKEAWAYS  # noqa: E402

A = os.path.join(HERE, "assets")
BG, CARD, LINE = RGBColor(0x0A, 0x10, 0x20), RGBColor(0x16, 0x1F, 0x36), RGBColor(0x2A, 0x35, 0x52)
INK, INK2, INK3 = RGBColor(0xF3, 0xEF, 0xE6), RGBColor(0xC4, 0xCA, 0xD8), RGBColor(0x8A, 0x94, 0xAD)
GOLD = RGBColor(0xD9, 0xA4, 0x41)
MCOL = {"opencv": RGBColor(0x33, 0x8C, 0xED), "gan": RGBColor(0xE7, 0x66, 0x24), "vqvae_pixelcnn": RGBColor(0x00, 0xA8, 0x88)}
TITLE_FONT, BODY_FONT = "Cambria", "Calibri"
W, H = Inches(13.333), Inches(7.5)

prs = Presentation()
prs.slide_width, prs.slide_height = W, H
BLANK = prs.slide_layouts[6]
N_SLIDES = 20
count = [0]


def runs(par, text, size, color=INK2, font=BODY_FONT, bold=False):
    """**gras** et <b>gras</b> dans un paragraphe."""
    for tok in re.split(r"(\*\*.+?\*\*|<b>.+?</b>)", text):
        if not tok:
            continue
        b = tok.startswith("**") or tok.startswith("<b>")
        r = par.add_run()
        r.text = re.sub(r"^\*\*|\*\*$|^<b>|</b>$", "", tok)
        r.font.size, r.font.name, r.font.bold = Pt(size), font, bold or b
        r.font.color.rgb = INK if b else color


def textbox(s, x, y, w, h, text, size=18, color=INK2, font=BODY_FONT, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs(p, line, size, color, font, bold)
    return tb


def rect(s, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06):
    r = s.shapes.add_shape(shape, x, y, w, h)
    r.fill.solid(); r.fill.fore_color.rgb = fill
    if line is None:
        r.line.fill.background()
    else:
        r.line.color.rgb = line; r.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        r.adjustments[0] = radius
    r.shadow.inherit = False
    return r


def new_slide(kicker=None, title=None):
    count[0] += 1
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    if kicker or title:
        _fade(s.shapes.add_picture(os.path.join(A, "zellige_deco.png"), W - Inches(2.4), Inches(-0.9), Inches(3.3)))
    rect(s, 0, H - Inches(0.07), int(W * count[0] / N_SLIDES), Inches(0.07), GOLD, shape=MSO_SHAPE.RECTANGLE)
    textbox(s, Inches(0.7), H - Inches(0.48), Inches(6), Inches(0.3), "EMSI · IA générative visuelle · Projet 1", 10, INK3)
    textbox(s, W - Inches(1.7), H - Inches(0.48), Inches(1), Inches(0.3), f"{count[0]} / {N_SLIDES}", 10, INK3, align=PP_ALIGN.RIGHT)
    y = Inches(0.55)
    if kicker:
        rect(s, Inches(0.7), y + Inches(0.13), Inches(0.38), Inches(0.035), GOLD, shape=MSO_SHAPE.RECTANGLE)
        textbox(s, Inches(1.18), y, Inches(8), Inches(0.35), kicker.upper(), 12, GOLD, bold=True)
        y += Inches(0.42)
    if title:
        textbox(s, Inches(0.7), y, Inches(10.6), Inches(0.9), title, 32, INK, TITLE_FONT, bold=True)
    return s


def _fade(pic):
    """Rend le décor discret (alpha 18 %)."""
    from lxml import etree
    blip = pic._element.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}blip")
    a = etree.SubElement(blip, "{http://schemas.openxmlformats.org/drawingml/2006/main}alphaModFix")
    a.set("amt", "18000")


def bullets(s, x, y, w, items, size=18, gap=0.12, h=None):
    tb = s.shapes.add_textbox(x, y, w, h or Inches(0.5 * len(items)))
    tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(size * gap * 4)
        r = p.add_run(); r.text = "◆  "; r.font.size = Pt(size * .7); r.font.color.rgb = GOLD; r.font.name = BODY_FONT
        runs(p, it, size)
    return tb


def picture(s, path, x, y, w=None, h=None, pad=Inches(0.1)):
    im = Image.open(path); ar = im.height / im.width
    if w is None:
        w = int(h / ar)
    if h is None:
        h = int(w * ar)
    rect(s, x - pad, y - pad, w + 2 * pad, h + 2 * pad, RGBColor(255, 255, 255), radius=0.03)
    s.shapes.add_picture(path, x, y, w, h)
    return h


def card(s, x, y, w, h, title, text, accent=None, tag=None, tag_color=None, size=15, title_size=19):
    rect(s, x, y, w, h, CARD, LINE)
    if accent:
        rect(s, x, y, w, Inches(0.06), accent, shape=MSO_SHAPE.RECTANGLE)
    yy = y + Inches(0.22)
    if tag:
        textbox(s, x + Inches(0.25), yy, w - Inches(0.5), Inches(0.3), tag.upper(), 10, tag_color or GOLD, bold=True)
        yy += Inches(0.32)
    textbox(s, x + Inches(0.25), yy, w - Inches(0.5), Inches(0.45), title, title_size, INK, bold=True)
    textbox(s, x + Inches(0.25), yy + Inches(0.48), w - Inches(0.5), h - (yy - y) - Inches(0.6), text, size, INK2)


def stat(s, x, y, num, label, color=INK, w=Inches(2.8)):
    textbox(s, x, y, w, Inches(0.8), num, 40, color, TITLE_FONT, bold=True)
    textbox(s, x, y + Inches(0.78), w, Inches(0.5), label, 13, INK3)


def table(s, x, y, w, header, rows, colw, best=(), size=13, dots=None):
    shp = s.shapes.add_table(len(rows) + 1, len(header), x, y, w, Inches(0.38) * (len(rows) + 1))
    t = shp.table
    tblPr = shp._element.graphic.graphicData.tbl.tblPr
    tblPr.set("bandRow", "0"); tblPr.set("firstRow", "0")
    for j, cw in enumerate(colw):
        t.columns[j].width = Inches(cw)
    for i in range(len(rows) + 1):
        t.rows[i].height = Inches(0.36)
        for j in range(len(header)):
            c = t.cell(i, j)
            c.fill.solid(); c.fill.fore_color.rgb = CARD if i else RGBColor(0x10, 0x18, 0x2E)
            c.margin_left = c.margin_right = Inches(0.08); c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            txt = header[j] if i == 0 else str(rows[i - 1][j])
            if dots and i > 0 and j == 0:
                d = p.add_run(); d.text = "●  "; d.font.size = Pt(size); d.font.color.rgb = dots[i - 1]
            r = p.add_run(); r.text = txt; r.font.size = Pt(size - (1 if i == 0 else 0)); r.font.name = BODY_FONT
            isbest = (i - 1, j) in best
            r.font.bold = i == 0 or isbest
            r.font.color.rgb = INK3 if i == 0 else (INK if isbest else INK2)
            if isbest:
                r2 = p.add_run(); r2.text = " ●"; r2.font.size = Pt(9); r2.font.color.rgb = GOLD
    return shp


def main():
    S = load()
    br, R, T = S["by_ratio"], S["ratios"], S["text"]
    g = lambda m, r, k: float(br.loc[(m, r), k])
    sp = S["split"]

    # 1 titre
    s = new_slide()
    s.shapes.add_picture(os.path.join(A, "zellige_deco.png"), Inches(7.9), Inches(0.9), Inches(5.6))
    rect(s, Inches(0.7), Inches(0.45), Inches(6.6), Inches(1.05), RGBColor(255, 255, 255), radius=0.12)
    s.shapes.add_picture(os.path.join(A, "logo_emsi.png"), Inches(0.9), Inches(0.58), height=Inches(0.8))
    s.shapes.add_picture(os.path.join(A, "logo_honoris.png"), Inches(5.05), Inches(0.58), height=Inches(0.8))
    textbox(s, Inches(0.7), Inches(2.0), Inches(7), Inches(0.4), "PROJET 1 · IA GÉNÉRATIVE VISUELLE", 13, GOLD, bold=True)
    textbox(s, Inches(0.7), Inches(2.45), Inches(7.4), Inches(1.9), "Restaurer le patrimoine\npar inpainting", 42, INK, TITLE_FONT, bold=True)
    textbox(s, Inches(0.7), Inches(4.5), Inches(6.8), Inches(0.9),
            "Compléter la partie manquante d'un zellige marocain et proposer **plusieurs restaurations cohérentes**.", 19)
    textbox(s, Inches(0.7), Inches(5.5), Inches(7), Inches(1.2),
            "RÉALISÉ PAR\n**Alae Lahbichi · Haythame Benladoul · Mohamed Rayan Souleimani**", 13, INK3)
    textbox(s, Inches(0.7), Inches(6.25), Inches(7.4), Inches(0.6),
            "ENCADRÉ PAR  **Pr. Mohammed El Hassouni**   ·   5ᵉ année IASDR 4 – SG 2   ·   2026 – 2027", 13, INK3)

    # 2 plan
    s = new_slide("Plan de la présentation", "Cinq étapes, du problème à la conclusion")
    parts = [("01", "Contexte &\ndonnées", ["Le problème", "Jeu Moroccan Zellige", "Masques 10 · 20 · 40 %"], "3 – 5"),
             ("02", "Méthodes", ["OpenCV Telea (baseline)", "VQ-VAE + PixelCNN", "GAN U-Net + PatchGAN"], "6 – 9"),
             ("03", "Évaluation &\nrésultats", ["Protocole et métriques", "Chiffres et visuels", "Diversité, taille du trou, coût"], "10 – 15"),
             ("04", "Analyse &\ndémo", ["Où ça échoue", "Démo interactive", "Reproductibilité"], "16 – 17"),
             ("05", "Éthique &\nconclusion", ["Une proposition, pas une vérité", "Ce qu'il faut retenir"], "18 – 19")]
    cw, gap, y0 = Inches(2.24), Inches(0.24), Inches(2.1)
    rect(s, Inches(1.2), y0 + Inches(0.6), Inches(10.9), Inches(0.03), GOLD, shape=MSO_SHAPE.RECTANGLE)
    for i, (n, t, items, sl) in enumerate(parts):
        x = Inches(0.7) + i * (cw + gap)
        rect(s, x, y0, cw, Inches(4.3), CARD, LINE)
        rect(s, x, y0, cw, Inches(0.06), GOLD, shape=MSO_SHAPE.RECTANGLE)
        c = s.shapes.add_shape(MSO_SHAPE.OVAL, x + Inches(0.22), y0 + Inches(0.28), Inches(0.66), Inches(0.66))
        c.fill.solid(); c.fill.fore_color.rgb = BG; c.line.color.rgb = GOLD; c.line.width = Pt(2); c.shadow.inherit = False
        textbox(s, x + Inches(0.22), y0 + Inches(0.28), Inches(0.66), Inches(0.66), n, 18, GOLD, TITLE_FONT, bold=True,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        textbox(s, x + Inches(0.22), y0 + Inches(1.1), cw - Inches(0.4), Inches(0.8), t, 18, INK, TITLE_FONT, bold=True)
        bullets(s, x + Inches(0.22), y0 + Inches(1.95), cw - Inches(0.4), items, 13, gap=0.06)
        textbox(s, x + Inches(0.22), y0 + Inches(3.8), cw - Inches(0.4), Inches(0.3), f"DIAPOS {sl}", 10, INK3, bold=True)

    # 3 problème
    s = new_slide("Le problème", "Un zellige abîmé : que mettre dans le trou ?")
    bullets(s, Inches(0.7), Inches(2.0), Inches(7.2), [
        "Les zelliges et manuscrits se dégradent : carreaux tombés, taches, fissures.",
        "L'**inpainting** reconstruit la zone manquante à partir du reste de l'image.",
        "Il n'y a **pas une seule bonne réponse** : plusieurs motifs sont plausibles.",
        "But : **4 propositions** variées, sur un GPU de 12 Go, comparées à une méthode simple."], 19)
    card(s, Inches(8.4), Inches(2.0), Inches(4.2), Inches(3.6), "Les 4 missions du sujet",
         "① Petit jeu de zelliges libres de droits\n② Zones manquantes artificielles\n③ Comparer **méthode simple**, **GAN**, **VQ-VAE + PixelCNN**\n④ Effet de la **taille du trou**", GOLD)

    # 3 données
    s = new_slide("Données", f"Moroccan Zellige (Kaggle) · {sum(sp.values())} images")
    for i, (n, l) in enumerate([(sp["train"], "entraînement (70 %)"), (sp["val"], "validation (15 %)"),
                                (sp["test"], "test (15 %)"), ("128²", "pixels par image")]):
        stat(s, Inches(0.7 + 3.1 * i), Inches(2.0), f"{n}", l)
    picture(s, os.path.join(A, "dataset_strip.jpg"), Inches(0.8), Inches(3.75), w=Inches(11.7))
    textbox(s, Inches(0.7), Inches(5.35), Inches(11), Inches(0.4),
            "Zelliges marocains (63 %) et autres carreaux décoratifs (37 %). Licence DbCL-1.0, découpage aléatoire fixé (graine 42).", 13, INK3)

    # 4 masques
    s = new_slide("Préparation", "On abîme les images nous-mêmes")
    bullets(s, Inches(0.7), Inches(2.0), Inches(6.3), [
        "**3 formes** : carré aléatoire, traits irréguliers, carré central.",
        "**3 tailles** : 10 %, 20 %, 40 % de l'image.",
        "On garde l'original : on peut **mesurer** l'erreur.",
        "Entraînement : masque tiré au hasard. Test : **mêmes masques** pour toutes les méthodes."], 19)
    picture(s, os.path.join(A, "masques.png"), Inches(7.9), Inches(1.4), h=Inches(5.3))

    # 5 méthodes
    s = new_slide("Méthodes", "Trois approches, de la plus simple à la plus riche")
    card(s, Inches(0.7), Inches(2.1), Inches(3.8), Inches(3.9), "OpenCV Telea",
         "Propage les couleurs des bords vers l'intérieur. **Aucun apprentissage**, très rapide.\n\n0 paramètre",
         tag="Baseline", tag_color=MCOL["opencv"])
    card(s, Inches(4.75), Inches(2.1), Inches(3.8), Inches(3.9), "GAN",
         f"Un **générateur U-Net** remplit le trou ; un **discriminateur** juge si le résultat a l'air réel.\n\n{fr(S['params']['gan'], 1)} M paramètres",
         tag="Adversarial", tag_color=MCOL["gan"])
    card(s, Inches(8.8), Inches(2.1), Inches(3.8), Inches(3.9), "VQ-VAE + PixelCNN",
         f"L'image devient une **grille de codes** ; le PixelCNN **tire au sort** les codes manquants → plusieurs propositions.\n\n{fr(S['params']['vqvae_pixelcnn'], 1)} M paramètres",
         accent=GOLD, tag="Probabiliste", tag_color=MCOL["vqvae_pixelcnn"])

    # 6 VQ-VAE
    s = new_slide("VQ-VAE + PixelCNN · étape 1", "Le VQ-VAE transforme l'image en « mots visuels »")
    steps = [("Image", "128 × 128 × 3"), ("Encodeur", "2 convolutions ÷2"), ("Grille de codes", "32 × 32 indices\nparmi 512"), ("Décodeur", "image 128²")]
    for i, (a, b) in enumerate(steps):
        x = Inches(0.7 + 1.78 * i)
        rect(s, x, Inches(2.1), Inches(1.5), Inches(1.15), CARD, LINE)
        textbox(s, x, Inches(2.18), Inches(1.5), Inches(0.35), a, 14, INK, bold=True, align=PP_ALIGN.CENTER)
        textbox(s, x, Inches(2.55), Inches(1.5), Inches(0.6), b, 11, INK3, align=PP_ALIGN.CENTER)
        if i < 3:
            textbox(s, x + Inches(1.5), Inches(2.4), Inches(0.28), Inches(0.4), "→", 18, GOLD, align=PP_ALIGN.CENTER)
    bullets(s, Inches(0.7), Inches(3.7), Inches(6.8), [
        "Chaque code = un petit motif de 4 × 4 pixels appris (dictionnaire de **512 vecteurs**).",
        f"Dictionnaire mis à jour par moyenne mobile, codes inutilisés relancés → **~{fr(S['vq_ppl'], 0)}** codes utilisés.",
        f"Reconstruction : MSE de validation {fr(S['vq_best_mse'], 4)} (≈ {fr(S['vq_psnr'], 1)} dB)."], 17)
    picture(s, os.path.join(A, "vqvae_reconstruction.png"), Inches(7.9), Inches(2.3), w=Inches(4.8))

    # 7 PixelCNN
    s = new_slide("VQ-VAE + PixelCNN · étape 2", "Le PixelCNN remplit les codes un par un")
    bullets(s, Inches(0.7), Inches(2.0), Inches(7.0), [
        "Ordre de lecture : ligne par ligne, de gauche à droite.",
        "Chaque code manquant est **tiré au sort** selon une loi de probabilité sur les 512 codes.",
        "**Conditionné** par les codes connus autour du trou (convolutions dilatées) : il voit aussi ce qu'il y a en dessous.",
        f"4 tirages → **4 propositions**. Température **T = {fr(S['best_t'], 1)}** choisie sur la validation."], 18)
    import random
    random.seed(1)
    pal = [RGBColor(0x0F, 0x8A, 0x64), RGBColor(0x1D, 0x4E, 0x89), RGBColor(0xD9, 0xA4, 0x41), RGBColor(0xF3, 0xEF, 0xE6), RGBColor(0xC2, 0x55, 0x3A)]
    N, cs = 12, Inches(0.36)
    for r in range(N):
        for c in range(N):
            hole = 4 <= r < 8 and 3 <= c < 9
            done = hole and (r - 4) * 6 + (c - 3) < 10
            col = pal[(abs(r - 5.5) + abs(c - 5.5)).__int__() % 5]
            rr = rect(s, Inches(8.3) + c * cs, Inches(1.9) + r * cs, cs - Inches(0.04), cs - Inches(0.04),
                      (col if (not hole or done) else CARD), (GOLD if hole and not done else None), radius=0.15)
    textbox(s, Inches(8.3), Inches(6.3), Inches(4.3), Inches(0.4), "Cases or = codes encore à tirer, dans l'ordre de lecture.", 11, INK3)

    # 8 GAN
    s = new_slide("GAN", "Deux réseaux en compétition")
    steps = [("Image masquée", "+ masque + bruit"), ("Générateur U-Net", "convolutions dilatées"), ("Image complétée", "trou rempli"), ("Discriminateur", "PatchGAN : vrai ou faux ?")]
    for i, (a, b) in enumerate(steps):
        x = Inches(0.7 + 3.1 * i)
        rect(s, x, Inches(2.0), Inches(2.7), Inches(1.2), CARD, MCOL["gan"] if i in (1, 3) else LINE)
        textbox(s, x, Inches(2.12), Inches(2.7), Inches(0.4), a, 16, INK, bold=True, align=PP_ALIGN.CENTER)
        textbox(s, x, Inches(2.55), Inches(2.7), Inches(0.5), b, 12, INK3, align=PP_ALIGN.CENTER)
        if i < 3:
            textbox(s, x + Inches(2.7), Inches(2.35), Inches(0.4), Inches(0.4), "→", 20, GOLD, align=PP_ALIGN.CENTER)
    card(s, Inches(0.7), Inches(3.8), Inches(3.8), Inches(2.2), "Perte L1", "Ressembler à l'original (poids ×6 dans le trou).")
    card(s, Inches(4.75), Inches(3.8), Inches(3.8), Inches(2.2), "Perte adversariale", "Tromper le discriminateur (hinge, normalisation spectrale).")
    card(s, Inches(8.8), Inches(3.8), Inches(3.8), Inches(2.2), "Limite attendue", "Le générateur tend à **ignorer le bruit** : une seule réponse.")

    # 9 protocole
    s = new_slide("Protocole d'évaluation", "Comment on mesure une restauration")
    for i, (a, b) in enumerate([("PSNR du trou ↑", "Fidélité pixel à pixel, **dans la zone restaurée**."),
                                ("SSIM ↑", "Ressemblance des structures sur toute l'image."),
                                ("LPIPS ↓", "Distance **perçue** par un réseau profond, proche du jugement humain."),
                                ("Diversité ↑", "LPIPS moyen entre les 4 propositions d'une même image.")]):
        card(s, Inches(0.7 + 3.05 * i), Inches(2.1), Inches(2.85), Inches(2.6), a, b)
    textbox(s, Inches(0.7), Inches(5.2), Inches(11.8), Inches(0.8),
            f"Test : **{S['n_eval']} images × 3 formes × 3 tailles**  ·  même masque pour les 3 méthodes  ·  temps et mémoire GPU mesurés", 16)

    # 10 résultats
    s = new_slide("Résultats chiffrés", "Moyenne sur les 3 formes de masque")
    rows, best, dots = [], set(), []
    for r in R:
        for col, key, hi in ((2, "psnr_hole", True), (3, "ssim", True), (4, "lpips", False), (5, "diversity_lpips", True)):
            vals = [g(m, r, key) for m in METHODS]
            best.add((len(rows) + vals.index(max(vals) if hi else min(vals)), col))
        for m in METHODS:
            rows.append([LABEL[m], f"{int(r * 100)} %", fr(g(m, r, "psnr_hole")), fr(g(m, r, "ssim"), 3), fr(g(m, r, "lpips"), 3), fr(g(m, r, "diversity_lpips"), 3)])
            dots.append(MCOL[m])
    table(s, Inches(0.9), Inches(1.95), Inches(11.5), ["Méthode", "Trou", "PSNR trou ↑", "SSIM ↑", "LPIPS ↓", "Diversité ↑"],
          rows, [3.6, 1.2, 1.7, 1.6, 1.6, 1.8], best, 13, dots)
    textbox(s, Inches(0.9), Inches(6.0), Inches(11), Inches(0.4), "● meilleure valeur par taille de trou · PSNR en dB · jeu de test", 12, INK3)

    # 11 comparaison
    s = new_slide("Comparaison visuelle", "Ce que l'on voit")
    picture(s, os.path.join(A, "comparaison.png"), Inches(0.8), Inches(1.95), h=Inches(4.75))
    bullets(s, Inches(8.4), Inches(2.0), Inches(4.3), [re.sub(r"</?b>", "**", v) for v in SLIDE_VISUAL], 15)

    # 12 diversité
    s = new_slide("Plusieurs propositions", "Le point fort de VQ-VAE + PixelCNN")
    picture(s, os.path.join(A, "propositions.png"), Inches(0.8), Inches(1.95), h=Inches(4.75))
    stat(s, Inches(8.5), Inches(2.1), fr(T["div_gan"], 3), "diversité GAN", MCOL["gan"], Inches(2))
    stat(s, Inches(10.6), Inches(2.1), fr(T["div_vq"], 3), "diversité VQ-VAE + PixelCNN", MCOL["vqvae_pixelcnn"], Inches(2.2))
    textbox(s, Inches(8.5), Inches(3.6), Inches(4.2), Inches(2.6),
            "Le GAN redonne **presque la même image** : il ignore le bruit.\n\nLe PixelCNN **tire au sort** les codes et propose de vraies variantes.", 16)

    # 13 taille
    s = new_slide("Effet de la taille du trou")
    picture(s, os.path.join(A, "metriques_vs_taille.png"), Inches(0.9), Inches(1.25), w=Inches(11.5))
    textbox(s, Inches(0.8), Inches(5.35), Inches(5.7), Inches(1.6), T["size"], 14)
    textbox(s, Inches(6.9), Inches(5.35), Inches(5.7), Inches(1.6), T["temp"], 14)

    # 14 coût
    s = new_slide("Coût de calcul", "Vitesse, mémoire, taille des modèles")
    table(s, Inches(0.9), Inches(2.0), Inches(11.5), ["Méthode", "Paramètres", "4 propositions (s)", "Mémoire GPU (Mo)"],
          [[LABEL[m], f"{fr(S['params'][m], 1)} M" if S["params"][m] else "0", fr(S["sec4"][m], 3 if S["sec4"][m] < 0.1 else 2),
            f"{S['mem'][m]:,.0f}".replace(",", " ") if S["mem"][m] else "—"] for m in METHODS],
          [4.1, 2.4, 2.5, 2.5], (), 15, [MCOL[m] for m in METHODS])
    stat(s, Inches(0.9), Inches(4.1), fr(S["train_minutes"], 0), "minutes d'entraînement au total", w=Inches(3.6))
    stat(s, Inches(4.8), Inches(4.1), "< 12 Go", "VRAM : tourne sur Colab / Kaggle (T4)", w=Inches(3.6))
    stat(s, Inches(8.7), Inches(4.1), f"{fr(S['pc_acc'] * 100, 0)} %", "codes masqués bien prédits (validation)", w=Inches(3.8))

    # 15 échecs
    s = new_slide("Analyse critique", "Où ça échoue")
    bullets(s, Inches(0.7), Inches(2.0), Inches(6.8), [
        "**Grands trous (40 %)** : plus assez de contexte, le motif global se perd.",
        "**Symétries** : le modèle ne sait pas qu'une rosace doit être symétrique.",
        "**Détails fins** : la grille 32 × 32 de codes lisse les joints et les arêtes.",
        "PSNR faible pour tous : une restauration plausible n'est pas forcément **identique** à l'original."], 17)
    picture(s, os.path.join(A, "echecs.png"), Inches(8.6), Inches(1.4), h=Inches(5.4))

    # 16 livrables
    s = new_slide("Livrables", "Démo interactive et dépôt reproductible")
    bullets(s, Inches(0.7), Inches(2.0), Inches(5.8), [
        "Charger une image, **peindre** la zone abîmée au pinceau.",
        "Choisir la méthode → **4 propositions**.",
        "**python demo/app.py** (Gradio) ou dernière cellule du notebook sur Colab.",
        "**uvicorn demo.api.main:app** : API FastAPI + page web, comparaison des 3 méthodes.",
        "Reproduire : **python -m src.train** puis **python -m src.evaluate**, ou **00_projet_complet.ipynb**."], 16)
    rect(s, Inches(6.9), Inches(2.0), Inches(5.8), Inches(4.4), CARD, LINE)
    textbox(s, Inches(7.1), Inches(2.15), Inches(5.5), Inches(4.2),
            "**Restaurer-le-patrimoine-par-inpainting/**\n├── README.md\n├── notebooks/  00_projet_complet · 01 → 05\n├── src/  vqvae · pixelcnn · gan · train · evaluate\n"
            "├── configs/  default.yaml\n├── data/  download.py · DATA_CARD · split.csv\n├── results/  figures · metrics.csv · logs\n"
            "├── demo/  app.py (Gradio) · api/ (FastAPI)\n├── report/  rapport (docx + pdf)\n└── docs/  licences · fiche modèle · éthique", 13, INK2, "Menlo")

    # 17 éthique
    s = new_slide("Éthique & limites", "Une proposition, pas une vérité")
    card(s, Inches(0.7), Inches(2.1), Inches(3.8), Inches(3.4), "Transparence", "Une image restaurée par IA doit être **signalée** ; on garde toujours l'original.")
    card(s, Inches(4.75), Inches(2.1), Inches(3.8), Inches(3.4), "Patrimoine", "Outil d'aide pour visualiser des hypothèses ; la vraie restauration reste celle des **maâlems** et des experts.")
    card(s, Inches(8.8), Inches(2.1), Inches(3.8), Inches(3.4), "Biais", "37 % d'azulejos dans les données : risque de couleurs « portugaises » sur un zellige.")

    # 18 conclusion
    s = new_slide("Conclusion", "Ce qu'il faut retenir")
    for i, (t, b) in enumerate(TAKEAWAYS(S)):
        card(s, Inches(0.7 + 4.05 * i), Inches(2.1), Inches(3.8), Inches(3.0), t, re.sub(r"</?b>", "**", b), GOLD, title_size=17)
    textbox(s, Inches(0.7), Inches(5.6), Inches(11.8), Inches(0.8),
            "**Perspectives** : images 256², transformeur masqué (MaskGIT) à la place du PixelCNN, contrainte de symétrie, ajout de manuscrits Wikimedia.", 15)

    # 19 merci
    s = new_slide()
    rect(s, Inches(3.67), Inches(0.9), Inches(6), Inches(1.0), RGBColor(255, 255, 255), radius=0.12)
    s.shapes.add_picture(os.path.join(A, "logo_emsi.png"), Inches(3.87), Inches(1.03), height=Inches(0.74))
    s.shapes.add_picture(os.path.join(A, "logo_honoris.png"), Inches(7.6), Inches(1.03), height=Inches(0.74))
    textbox(s, 0, Inches(2.6), W, Inches(1.3), "Merci de votre attention", 54, INK, TITLE_FONT, bold=True, align=PP_ALIGN.CENTER)
    textbox(s, 0, Inches(4.0), W, Inches(0.5), "Place à vos questions.", 22, INK2, align=PP_ALIGN.CENTER)
    textbox(s, 0, Inches(4.9), W, Inches(0.9),
            "**Alae Lahbichi · Haythame Benladoul · Mohamed Rayan Souleimani**\nEncadré par Pr. Mohammed El Hassouni", 16, INK2,
            align=PP_ALIGN.CENTER)
    textbox(s, 0, Inches(6.2), W, Inches(0.4), "github.com/AlaeLahbichi/Restaurer-le-patrimoine-par-inpainting-", 13, INK3, align=PP_ALIGN.CENTER)

    out = os.path.join(HERE, "presentation_soutenance.pptx")
    prs.save(out)
    print(out, count[0], "diapositives")


if __name__ == "__main__":
    main()
