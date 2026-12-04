import pytest

pytest.importorskip("cv2")  # la CI n'installe pas encore OpenCV : test ignoré là-bas

import requests
from scripts import collect

CAMERA = {"id": "comedie", "player_url": "http://fake", "viewsurf_id": 1}
MEDIA = {
    "date": "2026-12-04T14:30:00+01:00",
    "poster": "//fake/media_1796391000.jpg",
}


@pytest.fixture(autouse=True)
def dossier_temporaire(tmp_path, monkeypatch):
    """Les images sont écrites dans un dossier temporaire, pas dans data/."""
    monkeypatch.setattr(collect, "OUT_DIR", tmp_path)
    monkeypatch.setattr(collect.time, "sleep", lambda s: None)
    return tmp_path


def video_en_panne(url):
    raise ValueError("vidéo illisible")


def photo_en_panne(url, dest):
    raise requests.ConnectionError("pas de réseau")


def photo_ok(url, dest):
    dest.write_bytes(b"fausse image")


def test_nom_du_fichier_utilise_l_heure_de_prise_de_vue(dossier_temporaire, monkeypatch):
    monkeypatch.setattr(collect, "frame_from_video", video_en_panne)
    monkeypatch.setattr(collect, "download_photo", photo_ok)
    collect.save_media(CAMERA, MEDIA)
    assert (dossier_temporaire / "comedie_20261204_143000.jpg").exists()


def test_repli_sur_la_photo_si_la_video_ne_marche_pas(monkeypatch):
    monkeypatch.setattr(collect, "frame_from_video", video_en_panne)
    monkeypatch.setattr(collect, "download_photo", photo_ok)
    assert collect.save_media(CAMERA, MEDIA) == "photo"


def test_camera_en_panne_donne_pas_de_donnee(dossier_temporaire, monkeypatch):
    monkeypatch.setattr(collect, "frame_from_video", video_en_panne)
    monkeypatch.setattr(collect, "download_photo", photo_en_panne)
    assert collect.save_media(CAMERA, MEDIA) == "pas_de_donnee"
    assert list(dossier_temporaire.iterdir()) == []  # aucun fichier, jamais un faux zéro


def test_sequence_deja_enregistree_n_est_pas_retraitee(dossier_temporaire, monkeypatch):
    (dossier_temporaire / "comedie_20261204_143000.jpg").write_bytes(b"x")
    monkeypatch.setattr(collect, "frame_from_video", video_en_panne)
    monkeypatch.setattr(collect, "download_photo", photo_en_panne)
    assert collect.save_media(CAMERA, MEDIA) == "deja_la"


def test_une_camera_en_panne_ne_bloque_pas_les_autres(monkeypatch):
    vues = []

    def fausse_liste(camera):
        if camera["id"] == "zuccarelli":
            raise requests.ConnectionError("caméra hors ligne")
        return [MEDIA]

    monkeypatch.setattr(collect, "list_medias", fausse_liste)
    monkeypatch.setattr(collect, "save_media", lambda cam, m: vues.append(cam["id"]) or "photo")

    config = {"cameras": [{"id": "zuccarelli"}, {"id": "comedie"}]}
    collect.collect_once(config)
    assert vues == ["comedie"]