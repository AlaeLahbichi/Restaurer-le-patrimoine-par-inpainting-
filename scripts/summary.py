"""Résumé des résultats (lu depuis results/) partagé par le rapport, les présentations et le README.
Les phrases d'analyse chiffrées sont conditionnées par les valeurs mesurées."""
import math
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
METHODS = ["opencv", "gan", "vqvae_pixelcnn"]
LABEL = {"opencv": "OpenCV (Telea)", "gan": "GAN", "vqvae_pixelcnn": "VQ-VAE + PixelCNN"}
MASK_FR = {"square": "carré", "irregular": "irrégulier", "central": "central"}


def fr(x, d=2):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def active_minutes(m):
    """Minutes de calcul réel : écarts entre époques plafonnés à 3x la médiane (exclut la veille du Mac)."""
    d = m.diff().fillna(m.iloc[0])
    return float(d.clip(upper=3 * d.median()).sum())


def load():
    agg = pd.read_csv(os.path.join(RES, "metrics.csv"))
    eff = pd.read_csv(os.path.join(RES, "efficiency.csv"))
    temp = pd.read_csv(os.path.join(RES, "temperature.csv"))
    logs = {k: pd.read_csv(os.path.join(RES, "logs", f"{k}.csv")) for k in ("vqvae", "pixelcnn", "gan")}
    split = pd.read_csv(os.path.join(ROOT, "data", "split.csv"))
    per_image = pd.read_csv(os.path.join(RES, "metrics_per_image.csv"))

    by_ratio = agg.groupby(["method", "ratio"])[["psnr", "psnr_hole", "ssim", "lpips", "diversity_lpips", "seconds"]].mean()
    by_mask = agg.groupby(["method", "mask"])[["psnr_hole", "ssim", "lpips", "diversity_lpips"]].mean()
    overall = agg.groupby("method")[["psnr_hole", "ssim", "lpips", "diversity_lpips"]].mean()
    ratios = sorted(agg.ratio.unique())

    def best(metric, ratio=None, higher=True):
        d = by_ratio.xs(ratio, level="ratio")[metric] if ratio is not None else overall[metric]
        return d.idxmax() if higher else d.idxmin()

    vq, pc, gn = logs["vqvae"], logs["pixelcnn"], logs["gan"]
    S = {
        "agg": agg, "eff": eff, "temp": temp, "logs": logs, "by_ratio": by_ratio, "by_mask": by_mask,
        "overall": overall, "ratios": ratios, "best_t": float(temp.loc[temp.lpips.idxmin(), "temperature"]),
        "per_image": per_image, "split": split.groupby("split").size().to_dict(),
        "labels": split.label.value_counts().to_dict(), "n_eval": int(per_image.image.nunique()),
        "vq_epochs": int(len(vq)), "vq_minutes": active_minutes(vq.minutes),
        "vq_best_mse": float(vq.val_mse.min()), "vq_ppl": float(vq.perplexity.iloc[-1]),
        "pc_epochs": int(len(pc)), "pc_minutes": active_minutes(pc.minutes),
        "pc_best_nll": float(pc.val_nll.min()), "pc_acc": float(pc.loc[pc.val_nll.idxmin(), "val_acc"]),
        "gan_epochs": int(len(gn)), "gan_minutes": active_minutes(gn.minutes),
        "params": dict(zip(eff.method, eff.params_M)),
        "sec4": dict(zip(eff.method, eff.seconds_4_proposals)),
        "mem": dict(zip(eff.method, eff.memory_MB)),
        "best": best,
    }
    S["train_minutes"] = S["vq_minutes"] + S["pc_minutes"] + S["gan_minutes"]
    S["vq_psnr"] = 10 * math.log10(4 / S["vq_best_mse"])
    S["text"] = sentences(S)
    return S


def sentences(S):
    br, ov, r = S["by_ratio"], S["overall"], S["ratios"]
    lo, hi = r[0], r[-1]
    g = lambda m, ratio, k: float(br.loc[(m, ratio), k])
    T = {}
    best_lp_hi = S["best"]("lpips", hi, higher=False)
    best_lp_lo = S["best"]("lpips", lo, higher=False)
    best_psnr = S["best"]("psnr_hole")
    T["lpips_small"] = (f"Pour les petits trous ({int(lo * 100)} %), le meilleur LPIPS est obtenu par "
                        f"<b>{LABEL[best_lp_lo]}</b> ({fr(g(best_lp_lo, lo, 'lpips'), 3)}).")
    T["lpips_big"] = (f"Pour les grands trous ({int(hi * 100)} %), c'est <b>{LABEL[best_lp_hi]}</b> qui obtient le meilleur LPIPS "
                      f"({fr(g(best_lp_hi, hi, 'lpips'), 3)}).")
    T["psnr"] = (f"Le PSNR dans le trou reste bas pour toutes les méthodes (de {fr(ov.psnr_hole.min(), 1)} à "
                 f"{fr(ov.psnr_hole.max(), 1)} dB en moyenne) : un motif plausible n'est pas identique pixel à pixel à l'original. "
                 f"Le meilleur PSNR revient à <b>{LABEL[best_psnr]}</b>.")
    deg = {m: g(m, hi, "lpips") - g(m, lo, "lpips") for m in METHODS}
    most, least = max(deg, key=deg.get), min(deg, key=deg.get)
    T["size"] = (f"Quand le trou passe de {int(lo * 100)} % à {int(hi * 100)} %, le LPIPS augmente pour toutes les méthodes. "
                 f"<b>{LABEL[most]}</b> se dégrade le plus (+{fr(deg[most], 3)}), <b>{LABEL[least]}</b> le moins (+{fr(deg[least], 3)}).")
    dg, dv = float(ov.loc["gan", "diversity_lpips"]), float(ov.loc["vqvae_pixelcnn", "diversity_lpips"])
    T["div_gan"], T["div_vq"] = dg, dv
    T["diversity"] = (f"Diversité moyenne entre les 4 propositions : <b>{fr(dv, 3)}</b> pour VQ-VAE + PixelCNN contre "
                      f"<b>{fr(dg, 3)}</b> pour le GAN" + (f", soit environ {fr(dv / dg, 0)} fois plus." if dg > 1e-6 else "."))
    t = S["temp"]
    lo_t, hi_t = t.iloc[0], t.iloc[-1]
    trend = ("baisse" if hi_t.diversity_lpips < lo_t.diversity_lpips else "augmente")
    T["temp"] = (f"Température du PixelCNN choisie sur la validation : <b>T = {fr(S['best_t'], 1)}</b> (LPIPS minimal). "
                 f"Entre T = {fr(lo_t.temperature, 1)} et T = {fr(hi_t.temperature, 1)}, le LPIPS passe de {fr(lo_t.lpips, 3)} à "
                 f"{fr(hi_t.lpips, 3)} et la diversité {trend} ({fr(lo_t.diversity_lpips, 3)} → {fr(hi_t.diversity_lpips, 3)}).")
    T["speed"] = (f"Pour 4 propositions : OpenCV {fr(S['sec4']['opencv'] * 1000, 0)} ms, GAN {fr(S['sec4']['gan'], 2)} s, "
                  f"VQ-VAE + PixelCNN {fr(S['sec4']['vqvae_pixelcnn'], 1)} s (le PixelCNN prédit les codes un par un).")
    return T


if __name__ == "__main__":
    S = load()
    print(S["by_ratio"].round(3))
    for k, v in S["text"].items():
        print(k, ":", v)
