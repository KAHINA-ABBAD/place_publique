"""Crée le jeu de référence : 120 images jamais vues, à compter à la main.

3 jours (9, 11, 13 décembre) × 2 caméras × 4 moments × 5 images.
Les images sont copiées dans data/reference/ et la liste est écrite dans
data/reference/verite_terrain.csv, avec des cases vides pour mes comptages.

L'ordre est rangé par tours : 1 image de chaque groupe (jour, caméra, moment),
puis 1 autre, etc. Où que je m'arrête de compter, j'ai un peu de tout.

Lancement (une seule fois) :
    python -m scripts.make_reference
"""
import hashlib
import random
import shutil
from pathlib import Path

import pandas as pd

COLLECT = Path("data/raw/collect")
REFERENCE = Path("data/reference")
CSV = REFERENCE / "verite_terrain.csv"
REGLAGE = Path("notebooks/comptages_test.csv")    # images déjà vues : interdites

JOURS = ["20261209", "20261211", "20261213"]
CAMERAS = ["comedie", "zuccarelli"]
TRANCHES = {"nuit": (0, 8), "matin": (8, 12), "apres_midi": (12, 17), "soir": (17, 24)}
PAR_GROUPE = 5
GRAINE = 2026
CLASSES = ["person", "bicycle", "car", "truck", "bus", "tram", "e_scooter"]


def heure(chemin):
    """comedie_20261209_143000.jpg -> 14"""
    return int(chemin.stem.split("_")[2][:2])


def empreinte(chemin):
    """Code unique de l'image : prouve qu'elle n'a pas été modifiée."""
    return hashlib.sha256(chemin.read_bytes()).hexdigest()[:16]


def main():
    if CSV.exists():
        raise SystemExit(f"{CSV} existe déjà : le jeu de référence ne se refait pas.")

    deja_vues = set(pd.read_csv(REGLAGE)["image"]) if REGLAGE.exists() else set()
    hasard = random.Random(GRAINE)

    # 1. tirer 5 images au hasard dans chaque groupe (jour, caméra, moment)
    groupes = []
    for jour in JOURS:
        for camera in CAMERAS:
            images = sorted(p for p in COLLECT.glob(f"{camera}_{jour}_*.jpg")
                            if "_s" not in p.stem and p.name not in deja_vues)
            for tranche, (debut, fin) in TRANCHES.items():
                groupe = [p for p in images if debut <= heure(p) < fin]
                if len(groupe) < PAR_GROUPE:
                    raise SystemExit(f"Pas assez d'images : {camera} {jour} {tranche}")
                groupes.append(hasard.sample(groupe, PAR_GROUPE))

    # 2. ranger par tours : 1 image de chaque groupe, puis 1 autre, etc.
    choix = []
    for tour in range(PAR_GROUPE):
        ordre = [g[tour] for g in groupes]
        hasard.shuffle(ordre)
        choix += ordre

    # 3. copier les images et écrire le CSV avec des cases vides
    REFERENCE.mkdir(parents=True, exist_ok=True)
    lignes = []
    for p in choix:
        shutil.copy2(p, REFERENCE / p.name)
        h = heure(p)
        ligne = {"image": p.name,
                 "camera": p.stem.split("_")[0],
                 "moment": "jour" if 8 <= h < 17 else "nuit",
                 "meteo": ""}
        ligne.update({c: "" for c in CLASSES})
        ligne["empreinte"] = empreinte(p)
        lignes.append(ligne)

    pd.DataFrame(lignes).to_csv(CSV, index=False)
    print(len(lignes), "images copiées dans", REFERENCE)


if __name__ == "__main__":
    main()