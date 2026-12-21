"""Remesure temps et mémoire, chaque méthode dans un processus neuf.
Sur MPS, la mémoire lue après une longue évaluation inclut tout le cache accumulé :
on relance donc une mesure propre par méthode et on réécrit results/efficiency.csv."""
import json
import os
import subprocess
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHILD = r"""
import json, sys
sys.path.insert(0, ".")
import pandas as pd
import src.evaluate as ev
from src.utils import load_config, get_device
from src.data import make_split, load_split
from src.inpaint import Inpainter
cfg = load_config()
t = pd.read_csv("results/temperature.csv")
cfg["pixelcnn"]["temperature"] = float(t.loc[t.lpips.idxmin(), "temperature"])
dev = get_device()
df = make_split(cfg["data_dir"], cfg["split_csv"], tuple(cfg["split"].values()), cfg["seed"])
test = load_split(df, cfg["data_dir"], "test", cfg["image_size"])[:16]
inp = Inpainter(cfg, dev)
ev.METHODS = (sys.argv[1],)
row = ev.efficiency(cfg, dev, inp, test).iloc[0].to_dict()
print("JSON" + json.dumps(row))
"""

rows = []
for method in ("opencv", "gan", "vqvae_pixelcnn"):
    out = subprocess.run([sys.executable, "-c", CHILD, method], cwd=ROOT, capture_output=True, text=True)
    line = [l for l in out.stdout.splitlines() if l.startswith("JSON")]
    if not line:
        sys.exit(out.stderr[-2000:])
    rows.append(json.loads(line[0][4:]))
    print(rows[-1])
pd.DataFrame(rows).to_csv(os.path.join(ROOT, "results", "efficiency.csv"), index=False)
