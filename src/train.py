import argparse
import os
import time

import pandas as pd
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

from src.data import InpaintDataset, load_split, make_split
from src.gan import Generator, PatchDiscriminator
from src.inpaint import pixelcnn_inputs
from src.pixelcnn import ConditionalPixelCNN
from src.utils import count_params, ensure_dir, get_device, load_config, seed_everything
from src.vqvae import VQVAE


def loaders(train_imgs, val_imgs, bs, seed):
    tr = InpaintDataset(train_imgs, augment=True, seed=seed)
    va = InpaintDataset(val_imgs, augment=False, seed=seed + 1)
    return tr, DataLoader(tr, bs, shuffle=True, drop_last=True), DataLoader(va, bs)


def save_log(rows, name, cfg):
    path = os.path.join(ensure_dir(os.path.join(cfg["results_dir"], "logs")), f"{name}.csv")
    pd.DataFrame(rows).to_csv(path, index=False)


def train_vqvae(cfg, device, train_imgs, val_imgs, epochs=None, max_minutes=None, log=print):
    c = cfg["vqvae"]
    model = VQVAE(c["hidden"], c["res_blocks"], c["embed_dim"], c["codebook_size"], c["beta"], c["ema_decay"]).to(device)
    log(f"VQ-VAE: {count_params(model) / 1e6:.2f} M paramètres")
    opt = torch.optim.Adam(model.parameters(), c["lr"])
    ds, tr, va = loaders(train_imgs, val_imgs, c["batch_size"], cfg["seed"])
    rows, best, t0 = [], 1e9, time.time()
    for ep in range(epochs or c["epochs"]):
        ds.epoch = ep
        model.train()
        tot = 0
        for x, _ in tr:
            x = x.to(device)
            rec, vq_loss, _, ppl = model(x)
            loss = F.mse_loss(rec, x) + vq_loss
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            tot += loss.item()
        model.eval()
        with torch.no_grad():
            val = sum(F.mse_loss(model(x.to(device))[0], x.to(device)).item() for x, _ in va) / len(va)
        rows.append({"epoch": ep + 1, "train_loss": tot / len(tr), "val_mse": val,
                     "perplexity": ppl.item(), "minutes": (time.time() - t0) / 60})
        if val < best:
            best = val
            torch.save(model.state_dict(), os.path.join(cfg["ckpt_dir"], "vqvae.pt"))
        if ep % 5 == 0 or ep == (epochs or c["epochs"]) - 1:
            log(f"[vqvae] ep {ep + 1} loss {tot / len(tr):.4f} val_mse {val:.4f} ppl {ppl.item():.0f}")
        save_log(rows, "vqvae", cfg)
        if max_minutes and (time.time() - t0) / 60 > max_minutes:
            break
    model.load_state_dict(torch.load(os.path.join(cfg["ckpt_dir"], "vqvae.pt"), map_location=device))
    return model.eval()


def pixelcnn_step(model, vqvae, x, m, dilation):
    damaged = x * (1 - m)
    with torch.no_grad():
        target = vqvae.encode(x)
        codes_d, cm, cond = pixelcnn_inputs(vqvae, damaged, m, dilation)
    inp = torch.where(cm, target, codes_d)
    logits = model(inp, model.cond_net(cond, cm))
    ce = F.cross_entropy(logits, target, reduction="none")
    acc = (logits.argmax(1) == target)[cm].float().mean()
    return ce[cm].mean(), acc


def train_pixelcnn(cfg, device, vqvae, train_imgs, val_imgs, epochs=None, max_minutes=None, log=print):
    c = cfg["pixelcnn"]
    model = ConditionalPixelCNN(cfg["vqvae"]["codebook_size"], c["channels"], c["layers"], c["cond_channels"]).to(device)
    log(f"PixelCNN: {count_params(model) / 1e6:.2f} M paramètres")
    opt = torch.optim.Adam(model.parameters(), c["lr"])
    n_ep = epochs or c["epochs"]
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, c["lr"], total_steps=n_ep * (len(train_imgs) // c["batch_size"]))
    ds, tr, va = loaders(train_imgs, val_imgs, c["batch_size"], cfg["seed"])
    rows, best, t0 = [], 1e9, time.time()
    for ep in range(n_ep):
        ds.epoch = ep
        model.train()
        tot = 0
        for x, m in tr:
            loss, _ = pixelcnn_step(model, vqvae, x.to(device), m.to(device), c["code_dilation"])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += loss.item()
        model.eval()
        with torch.no_grad():
            res = [pixelcnn_step(model, vqvae, x.to(device), m.to(device), c["code_dilation"]) for x, m in va]
        val = sum(r[0].item() for r in res) / len(res)
        acc = sum(r[1].item() for r in res) / len(res)
        rows.append({"epoch": ep + 1, "train_loss": tot / len(tr), "val_nll": val, "val_acc": acc,
                     "minutes": (time.time() - t0) / 60})
        if val < best:
            best = val
            torch.save(model.state_dict(), os.path.join(cfg["ckpt_dir"], "pixelcnn.pt"))
        if ep % 5 == 0 or ep == n_ep - 1:
            log(f"[pixelcnn] ep {ep + 1} nll {tot / len(tr):.3f} val_nll {val:.3f} val_acc {acc:.3f}")
        save_log(rows, "pixelcnn", cfg)
        if max_minutes and (time.time() - t0) / 60 > max_minutes:
            break
    model.load_state_dict(torch.load(os.path.join(cfg["ckpt_dir"], "pixelcnn.pt"), map_location=device))
    return model.eval()


def masked_l1(a, b, w):
    return (torch.abs(a - b) * w).sum() / (w.sum() * 3 + 1e-8)


def train_gan(cfg, device, train_imgs, val_imgs, epochs=None, max_minutes=None, log=print):
    c = cfg["gan"]
    G, D = Generator(c["base"]).to(device), PatchDiscriminator().to(device)
    log(f"GAN: G {count_params(G) / 1e6:.2f} M, D {count_params(D) / 1e6:.2f} M paramètres")
    opt_g = torch.optim.Adam(G.parameters(), c["lr_g"], betas=(0.5, 0.999))
    opt_d = torch.optim.Adam(D.parameters(), c["lr_d"], betas=(0.5, 0.999))
    ds, tr, va = loaders(train_imgs, val_imgs, c["batch_size"], cfg["seed"])
    rows, t0 = [], time.time()
    for ep in range(epochs or c["epochs"]):
        ds.epoch = ep
        G.train()
        sums = {"d": 0, "adv": 0, "l1": 0}
        for x, m in tr:
            x, m = x.to(device), m.to(device)
            out = G(x * (1 - m), m)
            comp = out * m + x * (1 - m)

            d_loss = F.relu(1 - D(x, m)).mean() + F.relu(1 + D(comp.detach(), m)).mean()
            opt_d.zero_grad(set_to_none=True)
            d_loss.backward()
            opt_d.step()

            adv = -D(comp, m).mean()
            l1 = c["lambda_hole"] * masked_l1(out, x, m) + c["lambda_valid"] * masked_l1(out, x, 1 - m)
            g_loss = l1 + c["lambda_adv"] * adv
            opt_g.zero_grad(set_to_none=True)
            g_loss.backward()
            opt_g.step()
            sums["d"] += d_loss.item(); sums["adv"] += adv.item(); sums["l1"] += l1.item()
        G.eval()
        with torch.no_grad():
            val = sum(masked_l1(G(x.to(device) * (1 - m.to(device)), m.to(device)), x.to(device), m.to(device)).item()
                      for x, m in va) / len(va)
        n = len(tr)
        rows.append({"epoch": ep + 1, "d_loss": sums["d"] / n, "g_adv": sums["adv"] / n, "g_l1": sums["l1"] / n,
                     "val_hole_l1": val, "minutes": (time.time() - t0) / 60})
        torch.save(G.state_dict(), os.path.join(cfg["ckpt_dir"], "gan_G.pt"))
        torch.save(D.state_dict(), os.path.join(cfg["ckpt_dir"], "gan_D.pt"))
        if ep % 5 == 0 or ep == (epochs or c["epochs"]) - 1:
            log(f"[gan] ep {ep + 1} D {sums['d'] / n:.3f} adv {sums['adv'] / n:.3f} L1 {sums['l1'] / n:.3f} val_hole_l1 {val:.4f}")
        save_log(rows, "gan", cfg)
        if max_minutes and (time.time() - t0) / 60 > max_minutes:
            break
    return G.eval()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--model", default="all", choices=["all", "vqvae", "pixelcnn", "gan"])
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--max-minutes", type=float)
    a = ap.parse_args()
    cfg = load_config(a.config)
    seed_everything(cfg["seed"])
    device = get_device()
    ensure_dir(cfg["ckpt_dir"])
    df = make_split(cfg["data_dir"], cfg["split_csv"], tuple(cfg["split"].values()), cfg["seed"])
    tr = load_split(df, cfg["data_dir"], "train", cfg["image_size"])
    va = load_split(df, cfg["data_dir"], "val", cfg["image_size"])
    print(f"device={device} train={len(tr)} val={len(va)}")
    if a.model in ("all", "vqvae"):
        train_vqvae(cfg, device, tr, va, a.epochs, a.max_minutes)
    if a.model in ("all", "pixelcnn"):
        v = cfg["vqvae"]
        vq = VQVAE(v["hidden"], v["res_blocks"], v["embed_dim"], v["codebook_size"]).to(device)
        vq.load_state_dict(torch.load(os.path.join(cfg["ckpt_dir"], "vqvae.pt"), map_location=device))
        train_pixelcnn(cfg, device, vq.eval(), tr, va, a.epochs, a.max_minutes)
    if a.model in ("all", "gan"):
        train_gan(cfg, device, tr, va, a.epochs, a.max_minutes)


if __name__ == "__main__":
    main()
