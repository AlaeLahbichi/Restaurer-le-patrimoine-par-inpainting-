"""Fiche de révision du projet (PDF A4, code couleur) : explication/FICHE_REVISION.pdf
Usage : python scripts/build_fiche_revision.py   (nécessite Google Chrome pour l'impression en PDF)
Les chiffres sont lus dans results/ ; rien n'est recopié à la main dans les tableaux de résultats."""
import glob
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from PIL import Image  # noqa: E402
from summary import LABEL, MASK_FR, METHODS, fr, load  # noqa: E402

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
S = load()
O, BR = S["overall"], S["by_ratio"]
CLS = {"opencv": "cv", "gan": "gan", "vqvae_pixelcnn": "vq"}
uri = lambda *p: Path(ROOT, *p).as_uri()
fig = lambda name, h, cap="": (f'<figure><img src="{uri("results", "figures", name)}" style="max-height:{h}mm">'
                               + (f"<figcaption>{cap}</figcaption>" if cap else "") + "</figure>")


def example_row():
    """Ligne centrale de comparaison.png (masque irrégulier 20 %), pour la première page."""
    im = Image.open(os.path.join(ROOT, "results", "figures", "comparaison.png")).convert("RGB")
    w, h = im.size
    out = os.path.join(tempfile.mkdtemp(), "exemple.png")
    im.crop((0, int(h * .342), w, int(h * .652))).save(out)
    return Path(out).as_uri()


def typo(html):
    """Espaces insécables (milliers, ponctuation, unités) dans le texte, jamais dans les balises."""
    def fix(t):
        t = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u00a0", t)
        return re.sub(r" (?=[;:?!%»])|(?<=«) |(?<=\d) (?=(?:Go|Mo|M|dB|ms|s|min|h|fois)\b)", "\u00a0", t)
    return "".join(x if x.startswith("<") else fix(x) for x in re.split(r"(<[^>]*>)", html))


EXAMPLE = example_row()
CSS = """
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}
:root{--data:#6a4bbc;--cv:#1f73d8;--gan:#dd5a14;--vq:#008a6e;--ev:#946200;--bad:#c1272d;--ink:#1b2230;--mute:#5a6475}
body{font-family:"Helvetica Neue",Arial,sans-serif;color:var(--ink);font-size:9.7pt;line-height:1.38}
.page{width:210mm;height:297mm;padding:11mm 13mm 13mm;position:relative;overflow:hidden;break-after:page;display:flex;flex-direction:column;gap:3.4mm}
.page:last-child{break-after:auto}
.foot{position:absolute;left:13mm;right:13mm;bottom:5.5mm;display:flex;justify-content:space-between;font-size:7.6pt;color:var(--mute)}
.t{color:#fff;background:var(--c);border-radius:2.4mm;padding:2.3mm 4mm;font-size:15pt;font-weight:700;display:flex;align-items:center;gap:3mm}
.t b{background:#fff;color:var(--c);border-radius:50%;width:8mm;height:8mm;display:grid;place-items:center;font-size:12pt;flex:none}
.t small{font-weight:400;font-size:9.5pt;margin-left:auto}
h3{font-size:11pt;color:var(--c);margin-bottom:1mm}
.data{--c:var(--data);--bg:#f3effc}.cv{--c:var(--cv);--bg:#ebf3fd}.gan{--c:var(--gan);--bg:#fdf0e8}.vq{--c:var(--vq);--bg:#e6f6f2}
.ev{--c:var(--ev);--bg:#fcf5e3}.bad{--c:var(--bad);--bg:#fdeced}.neu{--c:#2b3750;--bg:#f1f3f7}
.box{background:var(--bg);border-left:1.3mm solid var(--c);border-radius:1.6mm;padding:2.4mm 3.2mm}
.row{display:grid;gap:3mm}.c2{grid-template-columns:1fr 1fr}.c3{grid-template-columns:repeat(3,1fr)}.c6{grid-template-columns:repeat(6,1fr)}
ul{padding-left:4mm}li{margin:.35mm 0}li::marker{color:var(--c)}
em{font-style:normal;font-weight:700;color:var(--c)}
code{font-family:Menlo,monospace;font-size:8.3pt;background:#eceff4;border-radius:.8mm;padding:0 .8mm}
.f{font-family:Menlo,monospace;font-size:8.8pt;background:#fff;border:.25mm solid var(--c);border-radius:1.4mm;padding:1.5mm 2.4mm;margin:1mm 0;display:block}
.flow{display:flex;align-items:stretch;gap:1mm}
.flow>div{flex:1;background:var(--bg);border:.4mm solid var(--c);border-radius:1.8mm;padding:1.7mm 1.2mm;text-align:center;font-size:8.2pt;line-height:1.28}
.flow>div b{display:block;color:var(--c);font-size:9.4pt;margin-bottom:.4mm}
.flow>i{align-self:center;font-style:normal;color:#7a8498;font-weight:700;font-size:11pt}
table{border-collapse:collapse;width:100%;font-size:8.9pt}
th{background:#2b3750;color:#fff;padding:1.2mm 1.8mm;text-align:left;font-weight:600}
td{padding:1.05mm 1.8mm;border-bottom:.2mm solid #d5dae3;vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
td.m{font-weight:700;color:var(--c)}
td.best{font-weight:700;background:#fff1c4}
figure{text-align:center}figure img{max-width:100%;object-fit:contain}figcaption{font-size:8pt;color:var(--mute);margin-top:.5mm}
.kpi{background:var(--bg);border-radius:1.8mm;padding:2mm 1mm;text-align:center;font-size:7.9pt;line-height:1.25}
.kpi b{display:block;font-size:15pt;color:var(--c);line-height:1.15}
.tag{display:inline-block;background:var(--c);color:#fff;border-radius:4mm;padding:.5mm 2.8mm;font-size:8.6pt;font-weight:700}
svg text{font-family:"Helvetica Neue",Arial,sans-serif}
.qa p{margin-bottom:1.55mm}.qa em{display:block}
"""


def title(cls, n, text, small=""):
    return f'<div class="t {cls}"><b>{n}</b>{text}<small>{small}</small></div>'


def flow(*steps):
    out = [f'<div class="{c}"><b>{t}</b>{d}</div>' for c, t, d in steps]
    return '<div class="flow">' + "<i>→</i>".join(out) + "</div>"


def results_table():
    cols = [("psnr_hole", "PSNR trou ↑", 1, 1), ("ssim", "SSIM ↑", 3, 1), ("lpips", "LPIPS ↓", 3, -1),
            ("diversity_lpips", "Diversité ↑", 3, 1)]
    h = "<table><tr><th>Trou</th><th>Méthode</th>" + "".join(f'<th class="n">{c[1]}</th>' for c in cols) + "</tr>"
    groups = [(f"{int(r * 100)} %", BR.xs(r, level="ratio")) for r in S["ratios"]] + [("Moyenne", O)]
    for name, d in groups:
        for i, m in enumerate(METHODS):
            h += "<tr>" + (f'<td rowspan="3"><b>{name}</b></td>' if i == 0 else "") + f'<td class="m {CLS[m]}">{LABEL[m]}</td>'
            for k, _, dec, sign in cols:
                best = (d[k].idxmax() if sign > 0 else d[k].idxmin()) == m
                h += f'<td class="n{" best" if best else ""}">{fr(d.loc[m, k], dec)}</td>'
            h += "</tr>"
    return h + "</table>"


def shape_table():
    p = S["agg"].pivot_table(index=["mask", "ratio"], columns="method", values="lpips")
    h = "<table><tr><th>LPIPS ↓</th>" + "".join(f'<th class="n">{int(r * 100)} %</th>' for r in S["ratios"]) + "</tr>"
    for k in ("irregular", "square", "central"):
        h += f"<tr><td><b>{MASK_FR[k].capitalize()}</b></td>"
        for r in S["ratios"]:
            w = p.loc[(k, r)].idxmin()
            h += (f'<td class="n {CLS[w]}" style="background:var(--bg)"><b style="color:var(--c)">'
                  f'{"GAN" if w == "gan" else "VQ+Pix"} {fr(p.loc[(k, r), w], 3)}</b></td>')
        h += "</tr>"
    return h + "</table>"


def unet_svg():
    """U-Net : hauteur = résolution, étiquette = résolution et nombre de canaux."""
    enc = [(8, 46, "128²", "48"), (48, 36, "64²", "96"), (88, 26, "32²", "192"), (128, 24, "16²", "384")]
    dec = [(248, 26, "32²", "192"), (288, 36, "64²", "96"), (328, 46, "128²", "48")]
    o, base = [], 34
    def block(x, h, a, b, col, w=26):
        o.append(f'<rect x="{x}" y="{base - h / 2}" width="{w}" height="{h}" rx="2" fill="{col}"/>'
                 f'<text x="{x + w / 2}" y="{base + 1}" font-size="7" fill="#fff" text-anchor="middle" font-weight="700">{a}</text>'
                 f'<text x="{x + w / 2}" y="{base + 9}" font-size="5.6" fill="#fff" text-anchor="middle">{b} c.</text>')
    for (x1, h1, *_), (x2, *_) in zip(enc[:3], reversed(dec)):
        y = base + h1 / 2 + (4 if h1 > 40 else 9 if h1 > 30 else 14)
        o.append(f'<path d="M{x1 + 13} {base + h1 / 2}V{y}H{x2 + 13}V{base + h1 / 2 + 1}" fill="none" stroke="#f0a070" stroke-width="1.1" stroke-dasharray="3 2"/>')
    for x, h, a, b in enc:
        block(x, h, a, b, "#dd5a14")
    o.append(f'<rect x="164" y="{base - 11}" width="72" height="22" rx="3" fill="#8f3405"/><text x="200" y="{base - 1}" font-size="6.6" fill="#fff" text-anchor="middle" font-weight="700">conv. dilatées</text><text x="200" y="{base + 7}" font-size="6.2" fill="#fff" text-anchor="middle">2 · 4 · 8 · 1</text>')
    for x, h, a, b in dec:
        block(x, h, a, b, "#ee8a50")
    o.append(f'<text x="181" y="69" font-size="6" fill="#b05a28" text-anchor="middle">raccourcis (skip connections) : gardent les détails</text>')
    return f'<svg viewBox="0 0 362 73" style="width:100%">{"".join(o)}</svg>'


def raster_svg():
    """Grille de codes : connus / déjà générés / en cours / à venir."""
    n, c, o = 10, 9, []
    cur = (5, 5)
    for i in range(n):
        for j in range(n):
            hole = 3 <= i <= 7 and 3 <= j <= 7
            col = "#c9d2e0"
            if hole:
                col = "#008a6e" if (i, j) < cur else "#f2b705" if (i, j) == cur else "#fff"
            dash = ' stroke-dasharray="1.5 1"' if hole and (i, j) > cur else ""
            o.append(f'<rect x="{j * c + 1}" y="{i * c + 1}" width="{c - 1.2}" height="{c - 1.2}" rx="1" fill="{col}" stroke="#8a94a8" stroke-width=".35"{dash}/>')
            if (i, j) == cur:
                o.append(f'<text x="{j * c + 5}" y="{i * c + 7.4}" font-size="7" text-anchor="middle" font-weight="700">?</text>')
    for k, (col, t) in enumerate([("#c9d2e0", "code connu (fixe)"), ("#008a6e", "code déjà tiré"), ("#f2b705", "code en cours : 512 probabilités"), ("#fff", "pas encore vu")]):
        o.append(f'<rect x="98" y="{12 + k * 17}" width="8" height="8" rx="1" fill="{col}" stroke="#8a94a8" stroke-width=".4"/><text x="110" y="{18.6 + k * 17}" font-size="7">{t}</text>')
    o.append('<text x="98" y="88" font-size="6.6" fill="#5a6475">sens : gauche → droite, haut → bas</text>')
    return f'<svg viewBox="0 0 218 93" style="width:100%">{"".join(o)}</svg>'


def pages():
    g = lambda m, k, d=3: fr(O.loc[m, k], d)
    ratio_div = O.loc["vqvae_pixelcnn", "diversity_lpips"] / O.loc["gan", "diversity_lpips"]
    sec, mem = S["sec4"], S["mem"]
    acc = S["pc_acc"] * 100
    cen = S["agg"].set_index(["method", "mask", "ratio"]).lpips
    total = S["train_minutes"]
    P = []

    P.append(f"""
<div style="background:#0f1930;color:#fff;border-radius:3mm;padding:5.5mm 6mm">
  <div style="font-size:8.6pt;letter-spacing:.12em;color:#f0b94e;font-weight:700">FICHE DE RÉVISION · IA GÉNÉRATIVE VISUELLE · PROJET 1</div>
  <div style="font-size:22pt;font-weight:700;line-height:1.15;margin:1mm 0">Restaurer le patrimoine par inpainting</div>
  <div style="font-size:9pt;color:#cfd6e6">Alae Lahbichi · Haythame Benladoul · Mohamed Rayan Souleimani — Pr. Mohammed El Hassouni — EMSI 2026-2027</div>
</div>
<div><b>Code couleur :</b> &nbsp;<span class="tag data">Données &amp; masques</span> <span class="tag cv">OpenCV</span> <span class="tag gan">GAN</span> <span class="tag vq">VQ-VAE + PixelCNN</span> <span class="tag ev">Évaluation</span> <span class="tag bad">Piège / limite</span></div>
<div class="box neu"><h3>Le projet en 3 phrases</h3>
On efface une partie d'une photo de zellige (le <em>trou</em>) et trois méthodes la remplissent : c'est l'<em>inpainting</em>.
On compare une méthode classique, un GAN et un modèle génératif en deux étages, en chiffres et en images, avec des trous de 10, 20 et 40 %.
Une démo donne <em>4 propositions</em> pour une zone peinte à la main.</div>
<h3 class="neu" style="color:#2b3750;font-size:12.5pt;margin:0">Le pipeline de A à Z</h3>
{flow(("data", "1. Données", "1 560 images Kaggle"), ("data", "2. Préparer", "carré centré, 128×128, valeurs [-1, 1]"), ("data", "3. Découper", "70 / 15 / 15 graine 42"), ("data", "4. Masquer", "3 formes × 3 tailles"))}
<div style="text-align:center;color:#7a8498;font-weight:700;margin:-2.4mm 0">↓ &nbsp; la même image trouée et le même masque vont aux 3 méthodes &nbsp; ↓</div>
<div class="row c3">
  <div class="box cv"><h3>5a. OpenCV Telea</h3>Étale les couleurs du bord vers l'intérieur. Aucun apprentissage.</div>
  <div class="box gan"><h3>5b. GAN</h3>Un U-Net peint le trou, un PatchGAN juge si c'est crédible.</div>
  <div class="box vq"><h3>5c. VQ-VAE + PixelCNN</h3>L'image devient une grille de codes ; les codes manquants sont tirés au sort.</div>
</div>
<div style="text-align:center;color:#7a8498;font-weight:700;margin:-2.4mm 0">↓ &nbsp; collage : <span style="color:#1b2230">résultat = sortie × masque + original × (1 − masque)</span> &nbsp; ↓</div>
{flow(("ev", "6. Évaluer", "PSNR, SSIM, LPIPS, diversité, temps, mémoire"), ("ev", "7. Comparer", "par taille, par forme, en images"), ("neu", "8. Démo", "FastAPI + page web, ou Gradio"), ("neu", "9. Livrer", "dépôt GitHub, notebooks, rapport, soutenance"))}
<figure><img src="{EXAMPLE}" style="width:176mm"></figure>
<h3 class="neu" style="color:#2b3750;font-size:12.5pt;margin:0">Les 12 chiffres à connaître</h3>
<div class="row c6" style="gap:2mm">
  <div class="kpi data"><b>1 560</b>images (983 zelliges)</div><div class="kpi data"><b>1 092</b>train ; 234 val ; 234 test</div>
  <div class="kpi vq"><b>32×32</b>codes par image</div><div class="kpi vq"><b>512</b>codes dans le dictionnaire</div>
  <div class="kpi vq"><b>T = 1,0</b>température retenue</div><div class="kpi vq"><b>{acc:.0f} %</b>codes devinés justes</div>
  <div class="kpi gan"><b>{g("gan", "lpips")}</b>LPIPS du GAN (1ᵉʳ)</div><div class="kpi vq"><b>{g("vqvae_pixelcnn", "lpips")}</b>LPIPS VQ + PixelCNN</div>
  <div class="kpi cv"><b>{g("opencv", "lpips")}</b>LPIPS OpenCV</div><div class="kpi vq"><b>× {ratio_div:.0f}</b>plus varié que le GAN</div>
  <div class="kpi ev"><b>≈ {total / 60:.0f} h</b>d'entraînement (M3 Pro)</div><div class="kpi ev"><b>&lt; 0,5 Go</b>mémoire GPU en inférence</div>
</div>
<div class="box bad"><h3>La phrase à retenir</h3><b>Le GAN est le plus fidèle, VQ-VAE + PixelCNN est le seul vraiment varié, et la taille du trou décide de tout.</b>
Aucune méthode ne retrouve une rosace masquée en son centre : une sortie est une hypothèse, pas l'original.</div>""")

    P.append(title("data", 1, "Données et masques", "src/data.py · src/masks.py") + f"""
<div class="row c2">
  <div class="box data"><h3>Le jeu de données</h3><ul><li><em>Moroccan Zellige</em> (Kaggle, licence DbCL-1.0)</li><li>983 zelliges + 577 autres carreaux décoratifs : plus d'exemples de motifs géométriques</li><li>Découpage <em>1 092 / 234 / 234</em>, fixé par la graine 42 dans <code>data/split.csv</code></li></ul></div>
  <div class="box data"><h3>La préparation</h3><ul><li>Recadrage en carré centré, puis 128×128</li><li>Valeurs ramenées de [0, 255] à <em>[-1, 1]</em></li><li><em>Augmentation</em> (entraînement seulement) : miroirs et rotations de 90°. Un zellige tourné reste un zellige</li></ul></div>
</div>
<figure><img src="{uri('report', 'assets', 'donnees_exemples.png')}" style="max-height:52mm"></figure>
<div class="row" style="grid-template-columns:78mm 1fr;align-items:center">
  {fig("masques.png", 86)}
  <div><table><tr><th>Forme</th><th>Construction</th><th>Simule</th></tr>
    <tr><td class="m data">Carré</td><td>côté = 128 × √taille, position au hasard</td><td>un carreau tombé</td></tr>
    <tr><td class="m data">Irrégulier</td><td>traits au hasard, ajoutés jusqu'à atteindre la taille voulue</td><td>fissures, rayures</td></tr>
    <tr><td class="m data">Central</td><td>même carré, au centre</td><td>le cœur du motif perdu : le plus dur</td></tr></table>
    <div class="box data" style="margin-top:3mm"><b>Entraînement :</b> forme au hasard, taille de 5 à 45 %, nouveau trou à chaque époque. Le modèle ne peut pas mémoriser un masque.<br>
    <b>Test :</b> 10, 20, 40 %, <em>mêmes masques pour les 3 méthodes</em> (fixés par graine). La comparaison est juste.</div></div>
</div>
<div class="row c2">
  <div class="box neu"><h3>Pourquoi des trous artificiels ?</h3>On garde l'original, donc on peut <em>mesurer</em> l'erreur. Avec un vrai carreau cassé, on ne connaît pas la bonne réponse.</div>
  <div class="box neu"><h3>Pourquoi 128×128 ?</h3>Limite de 12 Go de VRAM, et le PixelCNN génère code par code : en 256×256, la grille passerait de 1 024 à 4 096 codes, soit 4 fois plus d'étapes.</div>
</div>
<div class="box bad"><h3>Piège</h3>Le dossier Kaggle <code>test/</code> n'est <b>pas</b> notre jeu de test : nous avons tout remélangé. Seule la colonne <code>split</code> de <code>data/split.csv</code> fait foi.</div>""")

    P.append(title("cv", 2, "OpenCV Telea : la référence", "src/baseline.py") + f"""
<div class="row c2">
  <div class="box cv"><h3>L'algorithme (Telea, 2004)</h3><ul><li>Part du <em>bord du trou</em> et avance vers le centre (<em>Fast Marching</em> : le pixel le plus proche du bord d'abord)</li><li>Chaque pixel = moyenne pondérée des voisins connus, dans un rayon de <em>5 pixels</em></li></ul></div>
  <div class="box cv"><h3>À dire</h3><ul><li>0 paramètre, 0 apprentissage, {sec['opencv'] * 1000:.0f} ms</li><li><b>+</b> discret sur les petits trous et les traits</li><li><b>−</b> croix floue sur les grands trous : il ne connaît aucun motif</li><li>Rôle : l'étalon à battre</li></ul></div>
</div>""" + title("gan", 3, "GAN : le faussaire et l'expert", "src/gan.py") + f"""
<div class="box gan" style="padding-bottom:1mm"><h3>Générateur : un U-Net ({fr(S['params']['gan'], 2)} M de paramètres)</h3>{unet_svg()}</div>
<div class="row c2">
  <div class="box gan"><h3>Générateur G (le faussaire)</h3><ul><li><em>Entrée, 5 canaux</em> : image trouée (3) + masque (1) + bruit z (1)</li><li>Réduit pour comprendre le contexte, puis reconstruit</li><li><em>Convolutions dilatées</em> : voir loin sans ajouter de paramètres</li><li>Sortie tanh dans [-1, 1]</li></ul></div>
  <div class="box gan"><h3>Discriminateur D : PatchGAN (1,25 M)</h3><ul><li>Reçoit l'image + le masque</li><li>Donne une <em>grille de 16×16 notes</em>, une par région, et non une note globale : il juge la texture locale</li><li><em>Normalisation spectrale</em> : empêche D de devenir trop fort et stabilise l'entraînement</li></ul></div>
</div>
<div class="box gan"><h3>Les pertes</h3>
<span class="f">G : 6 × L1(trou) + 1 × L1(reste) + 0,1 × adversariale</span>
<span class="f">D (hinge) : max(0, 1 − D(vrai)) + max(0, 1 + D(faux))</span>
<div class="row c3" style="margin-top:1mm"><div><em>L1</em> : rester fidèle à l'original, 6 fois plus fort dans le trou.</div><div><em>Adversariale</em> : avoir l'air réel, tromper D.</div><div><em>Hinge</em> : ne plus pousser quand D est déjà sûr de lui.</div></div></div>
<div class="row" style="grid-template-columns:1fr 78mm;align-items:center">
  <div class="box bad"><h3>Limite : 4 propositions presque identiques</h3>Diversité {g("gan", "diversity_lpips")} seulement. La L1 pousse vers <b>une seule</b> réponse moyenne, donc G apprend à <b>ignorer le bruit z</b> : c'est une forme d'<em>effondrement de mode</em>. Au-delà de 20 %, sortie floue et texture en damier.</div>
  <div class="box gan"><h3>À dire</h3><ul><li>Meilleurs PSNR, SSIM et LPIPS moyens</li><li>Couleurs fidèles</li><li>{fr(sec['gan'], 3)} s pour 4 propositions, {mem['gan']:.0f} Mo</li></ul></div>
</div>
<div class="box neu"><h3>Un pas d'entraînement</h3>① G remplit le trou → ② on colle le résultat dans l'image → ③ D apprend à séparer vrai et faux → ④ G apprend à tromper D tout en restant proche de l'original.</div>""")

    P.append(title("vq", 4, "Étage 1 : le VQ-VAE", "src/vqvae.py · 1,15 M de paramètres") + f"""
<div class="box vq"><b>Idée :</b> transformer l'image en <em>puzzle</em>. Chaque case de 4×4 pixels devient le numéro d'une pièce prise dans un catalogue de 512 pièces.</div>
{flow(("vq", "Image", "128×128×3"), ("vq", "Encodeur", "2 conv. ÷2 + 2 blocs résiduels"), ("vq", "Vecteurs", "32×32×64"), ("vq", "Quantifier", "vecteur le plus proche parmi 512"), ("vq", "Codes", "32×32 numéros 0 à 511"), ("vq", "Décodeur", "2 conv. transposées ×2"), ("vq", "Image", "128×128×3"))}
<div class="row c2">
  <div class="box vq"><h3>Quantifier, puis apprendre quand même</h3><span class="f">code = argmin‖z − eₖ‖² &nbsp; (k = 0…511)</span><ul><li>argmin n'a pas de gradient : on <em>recopie</em> celui du décodeur vers l'encodeur (<em>straight-through</em>)</li><li>Perte = MSE + 0,25 × ‖z − sg(e)‖² : la 2ᵉ partie garde l'encodeur près du dictionnaire</li></ul></div>
  <div class="box vq"><h3>Le dictionnaire (codebook)</h3><ul><li>Mis à jour par <em>moyenne mobile</em> (EMA, 0,99), pas par gradient : plus stable</li><li><em>Codes morts réinitialisés</em> avec de vrais vecteurs</li><li><em>Perplexité {S['vq_ppl']:.0f} / 512</em> : l'usage équivaut à {S['vq_ppl']:.0f} codes utilisés à parts égales. Le dictionnaire est bien exploité</li></ul></div>
</div>
{fig("vqvae_reconstruction.png", 40, f"Le VQ-VAE seul reconstruit bien les motifs (≈ {S['vq_psnr']:.0f} dB en validation) : la faiblesse finale ne vient pas de lui.")}
<div class="box neu"><b>Pourquoi passer par des codes ?</b> 128×128×3 = 49 152 valeurs deviennent 1 024 codes : <em>48 fois moins</em> d'éléments à générer, et chacun porte un petit motif.</div>
""" + title("vq", 5, "Étage 2 : le PixelCNN", "src/pixelcnn.py · 7,24 M de paramètres") + f"""
<div class="row" style="grid-template-columns:88mm 1fr;align-items:center">
  <div>{raster_svg()}</div>
  <div class="box vq"><h3>Il devine les codes un par un</h3><span class="f">p(codes) = Π p(codeᵢ | précédents, contexte)</span><ul><li><em>Autorégressif</em> : chaque code dépend des précédents</li><li>Il donne <em>512 probabilités</em>, puis on <em>tire au sort</em> : chaque essai est différent, d'où 4 propositions</li><li>Perte : entropie croisée, <em>sur le trou seulement</em></li></ul></div>
</div>
<div class="row c3">
  <div class="box vq"><h3>Convolutions masquées</h3><em>Type A</em> (1ʳᵉ couche) : ne voit pas la case à prédire. <em>Type B</em> (11 suivantes) : voit sa position. Sinon le modèle tricherait.</div>
  <div class="box vq"><h3>Couches à portes</h3><span class="f">tanh(a) × σ(b)</span>La porte σ choisit ce qui passe. Deux piles, <em>verticale + horizontale</em> : pas d'angle mort.</div>
  <div class="box vq"><h3>CondNet</h3>Réseau <em>non causal</em> : lit tous les codes connus <b>autour</b> du trou (8 blocs dilatés 1-2-4-8). Il donne le contexte, même en dessous.</div>
</div>""")

    P.append(title("vq", 6, "Restaurer avec VQ-VAE + PixelCNN", "src/inpaint.py") + f"""
{flow(("vq", "1. Encoder", "image trouée → 32×32 codes"), ("vq", "2. Repérer", "codes touchés par le trou + 1 case de marge"), ("vq", "3. Tirer", "PixelCNN remplit ces codes, 4 fois"), ("vq", "4. Décoder", "codes → image"), ("vq", "5. Coller", "seul le trou est remplacé"))}
<div class="row" style="grid-template-columns:1fr 80mm;align-items:center">
  <div><div class="box vq"><h3>La température T</h3><span class="f">probabilités = softmax(scores / T)</span><ul><li><em>T basse</em> : prend surtout le code le plus probable</li><li><em>T = 1</em> : tire selon les probabilités apprises</li><li>Choisie sur la <em>validation</em>, jamais sur le test : LPIPS de {fr(S['temp'].lpips.iloc[0], 3)} (T = 0,5) à {fr(S['temp'].lpips.iloc[-1], 3)} (T = 1,0)</li></ul></div>
  <div class="box bad" style="margin-top:3mm"><h3>Piège</h3>T = 1,0 est la <b>plus grande valeur testée</b> : on ne sait pas si une valeur plus grande ferait mieux. Autre surprise : la diversité <b>baisse</b> quand T monte.</div></div>
  {fig("temperature.png", 52)}
</div>
<div class="row c2">
  <div class="box vq"><h3>Points forts</h3><ul><li>Seule méthode avec de <em>vrais choix</em> : diversité {g("vqvae_pixelcnn", "diversity_lpips")}</li><li>Meilleur LPIPS sur les <em>blocs</em> (carré et central) de 20 et 40 %</li></ul></div>
  <div class="box bad"><h3>Limites</h3><ul><li>Texture « confettis », couleurs parfois étrangères au carreau</li><li>Bon code dans <b>{acc:.0f} %</b> des cas seulement (hasard : 0,2 %)</li><li>Lent : {fr(sec['vqvae_pixelcnn'], 1)} s pour 4 propositions</li></ul></div>
</div>""" + title("neu", 7, "Entraînement et outils", "src/train.py · configs/default.yaml") + f"""
<table><tr><th>Modèle</th><th class="n">Époques</th><th class="n">Lot</th><th>Optimiseur</th><th class="n">Durée</th><th>Modèle gardé</th></tr>
<tr><td class="m vq">VQ-VAE</td><td class="n">{S['vq_epochs']}</td><td class="n">32</td><td>Adam, 2e-4</td><td class="n">{S['vq_minutes']:.0f} min</td><td>meilleure MSE de validation</td></tr>
<tr><td class="m vq">PixelCNN</td><td class="n">{S['pc_epochs']}</td><td class="n">32</td><td>Adam, 3e-4, OneCycle, gradient limité à 1</td><td class="n">{S['pc_minutes']:.0f} min</td><td>meilleure perte de validation</td></tr>
<tr><td class="m gan">GAN</td><td class="n">{S['gan_epochs']}</td><td class="n">16</td><td>Adam, 2e-4, β = (0,5 ; 0,999), pour G et D</td><td class="n">{S['gan_minutes']:.0f} min</td><td>dernière époque</td></tr></table>
<div><b>Ordre obligatoire :</b> VQ-VAE, <u>puis</u> PixelCNN (il apprend sur les codes du VQ-VAE gelé). Le GAN est indépendant.</div>
{fig("entrainement.png", 27)}
<div class="row c3">
  <div class="box neu"><h3>Modèles et calcul</h3><ul><li><em>PyTorch</em> : réseaux, entraînement</li><li><em>MPS</em> (Mac M3 Pro) ou CUDA</li><li><em>OpenCV</em> : Telea, traits des masques</li></ul></div>
  <div class="box neu"><h3>Mesure et données</h3><ul><li><em>scikit-image</em> : SSIM</li><li><em>lpips</em> (AlexNet) : LPIPS</li><li><em>pandas, matplotlib</em> : tableaux, figures</li><li><em>kagglehub</em> : téléchargement</li></ul></div>
  <div class="box neu"><h3>Démo et partage</h3><ul><li><em>FastAPI + Uvicorn</em> : API et page web</li><li><em>Gradio</em> : démo rapide</li><li><em>Jupyter / Colab</em> : notebooks</li><li><em>Git / GitHub</em></li></ul></div>
</div>""")

    P.append(title("ev", 8, "Évaluation", f"src/evaluate.py · {S['n_eval']} images de test × 9 masques") + f"""
<table><tr><th>Métrique</th><th>Mesure</th><th>Sens</th><th>À savoir</th></tr>
<tr><td class="m ev">PSNR (trou)</td><td>écart pixel à pixel, en dB</td><td>↑</td><td>récompense le flou « prudent »</td></tr>
<tr><td class="m ev">SSIM</td><td>structure : luminosité, contraste, contours</td><td>↑ (max 1)</td><td>calculé sur toute l'image</td></tr>
<tr><td class="m ev">LPIPS</td><td>distance entre caractéristiques d'AlexNet</td><td>↓</td><td><b>la plus proche de l'œil humain</b></td></tr>
<tr><td class="m ev">Diversité</td><td>LPIPS moyen entre les 4 propositions</td><td>↑</td><td>varié ne veut pas dire juste</td></tr></table>
{results_table()}
{fig("metriques_vs_taille.png", 47)}
<div class="row c2" style="align-items:start">
  <div><h3 class="ev" style="color:var(--c)">Qui gagne selon la forme et la taille ?</h3>{shape_table()}</div>
  <div class="box ev"><h3>Lire les résultats</h3><ul><li><em>GAN 1ᵉʳ en moyenne</em> et sur tous les traits irréguliers</li><li><em>VQ + PixelCNN passe devant sur les blocs dès 20 %</em> (central 40 % : {fr(cen['vqvae_pixelcnn', 'central', 0.4], 3)} contre {fr(cen['gan', 'central', 0.4], 3)})</li><li>OpenCV se dégrade le plus vite quand le trou grandit</li><li>Irrégulier = facile (toujours un pixel connu tout près) ; central = difficile</li></ul></div>
</div>
<div class="box bad"><h3>Piège du jury : « OpenCV bat VQ-VAE + PixelCNN en PSNR : il est donc meilleur ? »</h3>Non. Le PSNR compare pixel à pixel : une tache floue de la bonne couleur moyenne est bien notée, un motif net mais décalé est puni. LPIPS et les images disent l'inverse.</div>""")

    P.append(title("ev", 9, "Ce que montrent les images", "results/figures/") + f"""
<div class="row" style="grid-template-columns:118mm 1fr;align-items:center">
  {fig("comparaison.png", 70)}
  <div style="display:grid;gap:2.5mm"><div class="box cv"><b>OpenCV</b> : étale les bords, croix floue sur 40 %.</div><div class="box gan"><b>GAN</b> : bonnes couleurs, prolonge les traits ; flou et damier sur 40 %.</div><div class="box vq"><b>VQ + PixelCNN</b> : texture nette, mais mosaïque sans géométrie.</div></div>
</div>
<div class="row" style="grid-template-columns:1fr 62mm;align-items:center">
  {fig("propositions.png", 73, "4 propositions par méthode : identiques pour le GAN, différentes pour le PixelCNN.")}
  {fig("echecs.png", 73, "Pires cas : trou central de 40 % sur motifs denses.")}
</div>
<div class="row c2">
  <div class="box bad"><h3>Pourquoi ça échoue ?</h3><ul><li>L'ordre de lecture ne voit pas la <em>symétrie</em></li><li>Une erreur de code se propage aux suivants</li><li>1 092 images, c'est peu pour apprendre 1 024 codes parmi 512</li><li>Un code couvre 4×4 pixels : détails fins perdus</li></ul></div>
  <div class="box neu"><h3>Comment faire mieux ?</h3><ul><li><em>Diffusion</em> ou transformeur masqué (<em>MaskGIT</em>)</li><li>Imposer la symétrie du zellige</li><li>256×256 et plus d'images</li><li>Avis d'artisans (maâlems)</li></ul></div>
</div>""" + title("neu", 10, "Démo", "demo/api/main.py · demo/app.py") + f"""
{flow(("neu", "Page web", "image + masque peint ou généré"), ("neu", "POST /api/inpaint", "image, masque, méthode, n, température"), ("neu", "Inpainter", "128×128 puis modèle choisi"), ("neu", "Réponse JSON", "propositions en PNG + temps"))}
<div>Lancer : <code>uvicorn demo.api.main:app --port 8000</code> puis <code>http://localhost:8000</code> (doc : <code>/docs</code>). Version Gradio : <code>python demo/app.py</code></div>
<div class="box neu"><b>Éthique :</b> toujours présenter une sortie comme une <em>proposition</em>, garder l'original, laisser l'expert décider.</div>""")

    P.append(title("bad", 11, "Questions probables du jury", "réponse en 10 secondes") + f"""
<div class="row c2 qa" style="align-items:start">
 <div>
  <div class="box gan"><p><em>Pourquoi le GAN répète-t-il la même réponse ?</em>La L1 impose une réponse moyenne ; il ignore le bruit z.</p>
  <p><em>À quoi servent les raccourcis du U-Net ?</em>À transmettre les détails fins perdus quand on réduit l'image.</p>
  <p><em>Pourquoi un PatchGAN ?</em>Un zellige est fait de petits motifs répétés : juger par région suffit et coûte moins.</p></div>
  <div class="box vq" style="margin-top:3mm"><p><em>Pourquoi deux étages ?</em>Le VQ-VAE compresse, le PixelCNN génère. Seul, le VQ-VAE ne sait pas inventer.</p>
  <p><em>Pourquoi le PixelCNN est-il lent ?</em>Un passage du réseau par code manquant, l'un après l'autre.</p>
  <p><em>Straight-through ?</em>On copie le gradient par-dessus l'argmin, qui n'est pas dérivable.</p>
  <p><em>Masque de type A ?</em>La première couche ne voit pas la case à prédire.</p>
  <p><em>{acc:.0f} % de bons codes, c'est mauvais ?</em>C'est {S['pc_acc'] * 512:.0f} fois mieux que le hasard, mais trop peu pour une géométrie exacte. Plusieurs codes proches donnent aussi presque la même image.</p></div>
 </div>
 <div>
  <div class="box ev"><p><em>Quelle métrique croire ?</em>LPIPS d'abord, puis les images ; le PSNR seul trompe.</p>
  <p><em>La comparaison est-elle juste ?</em>Oui : mêmes images, mêmes masques, test jamais utilisé pour régler.</p>
  <p><em>Quel modèle choisir ?</em>GAN pour la fidélité et la vitesse ; VQ-VAE + PixelCNN pour proposer des alternatives.</p>
  <p><em>Pourquoi le PSNR est-il si bas (9 à 12 dB) ?</em>Il est mesuré dans le trou seul, là où tout est inventé.</p></div>
  <div class="box data" style="margin-top:3mm"><p><em>Pourquoi garder les autres carreaux ?</em>Plus d'exemples de motifs géométriques répétés.</p>
  <p><em>Validation ou test ?</em>Validation : régler (température, meilleur modèle). Test : note finale.</p></div>
  <div class="box neu" style="margin-top:3mm"><p><em>Est-ce que ça tient dans 12 Go ?</em>Oui : moins de 0,5 Go en inférence ({mem['vqvae_pixelcnn']:.0f} Mo au maximum).</p>
  <p><em>Pourquoi pas la diffusion ?</em>Le sujet demande GAN et VQ-VAE + PixelCNN ; c'est notre première piste d'amélioration.</p></div>
 </div>
</div>
<div class="row c2" style="align-items:start">
 <div class="box neu"><h3>Mini-lexique</h3><ul><li><em>Époque</em> : un passage sur toutes les images</li><li><em>Lot (batch)</em> : images traitées ensemble</li><li><em>Latent</em> : version compressée de l'image</li><li><em>Autorégressif</em> : un élément après l'autre</li><li><em>Graine</em> : fixe le hasard pour refaire pareil</li><li><em>Inférence</em> : utiliser le modèle déjà entraîné</li></ul></div>
 <div class="box neu"><h3>Refaire tout le projet</h3><code>pip install -r requirements.txt</code><br><code>python data/download.py</code><br><code>python -m src.train --model all</code><br><code>python -m src.evaluate</code><br><code>uvicorn demo.api.main:app --port 8000</code><br>ou le notebook <code>notebooks/00_projet_complet.ipynb</code></div>
</div>
<div style="background:#0f1930;color:#fff;border-radius:2.4mm;padding:3.6mm 4.5mm"><b style="color:#f0b94e;font-size:11pt">À réciter avant de passer (30 secondes)</b><br>
« On a pris 1 560 carreaux, on y a fait des trous de 10, 20 et 40 %, et on a comparé trois méthodes. OpenCV étale les bords. Le GAN peint avec un U-Net jugé par un PatchGAN : c'est le plus fidèle, LPIPS {g('gan', 'lpips')}, mais il se répète. Le VQ-VAE transforme l'image en 1 024 codes et le PixelCNN tire les codes manquants : c'est {ratio_div:.0f} fois plus varié, mais le motif reste désorganisé. Plus le trou est grand, plus c'est difficile : on propose des hypothèses, l'expert décide. »</div>""")
    return P


def main():
    P = pages()
    body = "".join(f'<section class="page">{p}<div class="foot"><span>Fiche de révision · Inpainting de zelliges</span><span>{i} / {len(P)}</span></div></section>'
                   for i, p in enumerate(P, 1))
    html = f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Fiche de révision — Inpainting de zelliges</title><style>{CSS}</style></head><body>{typo(body)}</body></html>'
    folder = glob.glob(os.path.join(ROOT, "explication*"))[0]  # le nom du dossier finit par une espace
    out = os.path.join(folder, "FICHE_REVISION.pdf")
    tmp = os.environ.get("FICHE_HTML") or os.path.join(tempfile.mkdtemp(), "fiche.html")
    Path(tmp).write_text(html, encoding="utf-8")
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    f"--user-data-dir={tempfile.mkdtemp()}", f"--print-to-pdf={out}", Path(tmp).as_uri()],
                   check=True, capture_output=True, timeout=120)
    import pymupdf  # images recompressées : fichier léger à ouvrir sur téléphone
    doc = pymupdf.open(out)
    doc.rewrite_images(dpi_threshold=260, dpi_target=220, quality=88)
    data = doc.tobytes(garbage=4, deflate=True, use_objstms=1)
    doc.close()
    Path(out).write_bytes(data)
    print(out, len(P), "pages", len(data) // 1024, "Ko")


if __name__ == "__main__":
    main()
