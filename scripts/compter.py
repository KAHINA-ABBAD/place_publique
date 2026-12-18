"""Comptage à la main, en cliquant sur chaque objet.

Sert pour le jeu de référence et pour les images de réglage du notebook.
Les comptages sont enregistrés dans le CSV après chaque image.

Touches :
  1 à 7        choisir la classe : 1 person, 2 bicycle, 3 car, 4 truck, 5 bus, 6 tram, 7 e_scooter
  clic gauche  ajouter un objet de la classe choisie
  z            annuler le dernier clic
  v            changer de vue : image entière, puis les 4 quarts (zoom)
  m            changer la météo : sec, pluie, brouillard (seulement si le CSV a une colonne meteo)
  espace       enregistrer et passer à l'image suivante
  q            enregistrer et quitter (je reprends plus tard là où je me suis arrêtée)

Lancement :
    python -m scripts.compter                     # jeu de référence
    python -m scripts.compter --csv notebooks/comptages_test.csv --images data/raw/collect
"""
import argparse
from pathlib import Path

import cv2
import pandas as pd

CLASSES = ["person", "bicycle", "car", "truck", "bus", "tram", "e_scooter"]
COULEURS = [(0, 0, 255), (0, 200, 0), (255, 0, 0), (255, 255, 0),
            (0, 255, 255), (255, 0, 255), (0, 128, 255)]
METEOS = ["sec", "pluie", "brouillard"]
FENETRE = "comptage"


def vues(w, h):
    """Image entière, puis les 4 quarts."""
    return [(0, 0, w, h),
            (0, 0, w // 2, h // 2), (w // 2, 0, w // 2, h // 2),
            (0, h // 2, w // 2, h // 2), (w // 2, h // 2, w // 2, h // 2)]


def compter_image(chemin, meteo, numero, total):
    """Affiche une image et compte les clics. Renvoie (comptes, meteo, quitter)."""
    image = cv2.imread(str(chemin))
    if image is None:
        raise SystemExit(f"Image introuvable : {chemin}")
    h, w = image.shape[:2]
    etat = {"classe": 0, "points": [], "vue": 0, "meteo": meteo}

    def clic(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            x0, y0, _, _ = vues(w, h)[etat["vue"]]
            etat["points"].append((x + x0, y + y0, etat["classe"]))

    cv2.setMouseCallback(FENETRE, clic)

    while True:
        x0, y0, vw, vh = vues(w, h)[etat["vue"]]
        affiche = image[y0:y0 + vh, x0:x0 + vw].copy()
        rayon = 14 if etat["vue"] == 0 else 8
        for px, py, c in etat["points"]:
            if x0 <= px < x0 + vw and y0 <= py < y0 + vh:
                cv2.circle(affiche, (px - x0, py - y0), rayon, COULEURS[c], -1)

        comptes = [sum(1 for p in etat["points"] if p[2] == i) for i in range(len(CLASSES))]
        texte = f"{numero}/{total}  classe: {CLASSES[etat['classe']]}"
        if etat["meteo"]:
            texte += f"  meteo: {etat['meteo']}"
        texte += "  " + "  ".join(f"{c}={n}" for c, n in zip(CLASSES, comptes) if n)
        taille = 1.6 if etat["vue"] == 0 else 0.9
        cv2.rectangle(affiche, (0, 0), (vw, int(60 * taille)), (0, 0, 0), -1)
        cv2.putText(affiche, texte, (10, int(42 * taille)), cv2.FONT_HERSHEY_SIMPLEX,
                    taille, (255, 255, 255), 2)
        cv2.imshow(FENETRE, affiche)

        k = cv2.waitKey(30) & 0xFF
        if ord("1") <= k <= ord("7"):
            etat["classe"] = k - ord("1")
        elif k == ord("z") and etat["points"]:
            etat["points"].pop()
        elif k == ord("v"):
            etat["vue"] = (etat["vue"] + 1) % 5
        elif k == ord("m") and etat["meteo"]:
            etat["meteo"] = METEOS[(METEOS.index(etat["meteo"]) + 1) % len(METEOS)]
        elif k == ord(" "):
            return comptes, etat["meteo"], False
        elif k == ord("q"):
            return comptes, etat["meteo"], True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/reference/verite_terrain.csv")
    parser.add_argument("--images", default="data/reference")
    args = parser.parse_args()

    fichier = Path(args.csv)
    dossier = Path(args.images)
    df = pd.read_csv(fichier, dtype=str).fillna("")
    avec_meteo = "meteo" in df.columns          # le CSV de réglage n'a pas de météo

    a_faire = [i for i in df.index if df.loc[i, "person"] == ""]
    deja = len(df) - len(a_faire)
    print(deja, "images déjà comptées,", len(a_faire), "restantes")
    if not a_faire:
        return

    cv2.namedWindow(FENETRE, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(FENETRE, 1600, 900)

    for numero, i in enumerate(a_faire, start=deja + 1):
        meteo = (df.loc[i, "meteo"] or "sec") if avec_meteo else ""
        comptes, meteo, quitter = compter_image(dossier / df.loc[i, "image"],
                                                meteo, numero, len(df))
        df.loc[i, CLASSES] = [str(n) for n in comptes]
        if avec_meteo:
            df.loc[i, "meteo"] = meteo
        df.to_csv(fichier, index=False)          # enregistré après chaque image
        if quitter:
            break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()