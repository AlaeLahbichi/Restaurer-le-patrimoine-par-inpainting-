"""Télécharge le jeu Moroccan Zellige (Kaggle, ~37,5 Mo) dans data/raw/.
Usage : python data/download.py"""
import os
import shutil

import kagglehub

DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw", "moroccan-zellige")

if __name__ == "__main__":
    if os.path.isdir(DEST) and os.listdir(DEST):
        print("déjà présent :", DEST)
    else:
        src = kagglehub.dataset_download("anassiguedmi/moroccan-zellige")
        inner = os.path.join(src, "moroccan-zellige")
        shutil.copytree(inner if os.path.isdir(inner) else src, DEST, dirs_exist_ok=True)
        print("téléchargé dans", DEST)
