"""Collecte des images des webcams de Montpellier.

Pour chaque séquence publiée :
1. je lis la première image de la vidéo avec OpenCV ;
2. si la vidéo ne marche pas, je télécharge la photo publiée ;
3. si rien ne marche, je note « pas de donnée ».

Lancement :
    python -m scripts.collect          # tourne en boucle
    python -m scripts.collect --once   # un seul passage
"""
import argparse
import time
from datetime import datetime
from pathlib import Path

import cv2
import requests
import yaml

OUT_DIR = Path("data/raw/reference")
TIMEOUT = 30


def load_config(path="config.yaml"):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def list_medias(camera):
    """Liste des séquences publiées (les plus récentes en premier)."""
    url = f"{camera['player_url']}?a=medias&c={camera['viewsurf_id']}"
    resp = requests.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def frame_from_video(mp4_url):
    cap = cv2.VideoCapture(mp4_url)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise ValueError("vidéo illisible")
    return frame


def download_photo(jpg_url, dest):
    resp = requests.get(jpg_url, timeout=TIMEOUT)
    resp.raise_for_status()
    dest.write_bytes(resp.content)


def save_media(camera, media):
    """Enregistre une séquence. Renvoie 'video', 'photo', 'deja_la' ou 'pas_de_donnee'."""
    shot_time = datetime.fromisoformat(media["date"])  # heure de la prise de vue
    dest = OUT_DIR / f"{camera['id']}_{shot_time:%Y%m%d_%H%M%S}.jpg"
    if dest.exists():
        return "deja_la"

    jpg_url = "https:" + media["poster"]
    mp4_url = jpg_url.replace(".jpg", ".mp4")

    try:
        frame = frame_from_video(mp4_url)
        cv2.imwrite(str(dest), frame)
        return "video"
    except Exception:
        pass

    for _ in range(3):
        try:
            download_photo(jpg_url, dest)
            return "photo"
        except requests.RequestException:
            time.sleep(5)

    return "pas_de_donnee"


def collect_once(config):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for camera in config["cameras"]:
        try:
            medias = list_medias(camera)
        except Exception as e:
            print(f"[{camera['id']}] pas de donnée : {e}")
            continue  # une caméra en panne ne bloque pas les autres

        stats = {}
        for media in medias:
            result = save_media(camera, media)
            stats[result] = stats.get(result, 0) + 1
        print(f"[{camera['id']}] {stats}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    config = load_config()
    while True:
        collect_once(config)
        if args.once:
            break
        time.sleep(config["interval_minutes"] * 60)


if __name__ == "__main__":
    main()