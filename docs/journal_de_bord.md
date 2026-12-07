# Semaine 1 — Lancement du projet & mesure du comptage

## J1 — Jeudi 3 décembre

### Travail réalisé
- Lecture du sujet Place Publique
- Lecture des supports du cours (kick-off, fine-tuning YOLO)
- Création du repository Git `place_publique`
- Mise en place de la structure du projet :
  - `docs/`
  - `backend/`
  - `frontend/`
  - `scripts/`, `notebooks/`, `data/`, `tests/`
- Création de l'environnement virtuel Python
- Ajout du `.gitignore`, de `requirements.txt` et `requirements-dev.txt`
- Rédaction du README

### Choix du contexte
- Client : Ville de Montpellier
- Webcams : Mairie - Pont Jean Zuccarelli, Place de la Comédie
- Classes suivies :
  - piétons, vélos, voitures, camions, bus
  - tramways
  - trottinettes (ajoutées par fine-tuning)
- Une analyse toutes les 5 minutes

### Concepts étudiés
- classes COCO
- fine-tuning vs entraînement from scratch
- mAP et erreur de comptage
- occupation vs flux

---

## J2 — Vendredi 4 décembre

### Travail prévu
- Recherche d'une deuxième webcam à Montpellier
- Lancement de la collecte des images
- Rédaction des règles de comptage

### Travail réalisé
- Mise en place de la CI GitHub Actions avec un premier test
- Ajout du modèle de Pull Request
- Correction du `.gitignore` (images des webcams, modèles, base de données)
- Choix de la deuxième webcam : Place de la Comédie
- Étude des webcams de la Ville de Montpellier (Viewsurf) :
  - pas de flux en direct, la caméra publie des séquences vidéo et une photo
  - Place de la Comédie : une séquence toutes les 5 minutes
  - Pont Jean Zuccarelli : une séquence toutes les 30 minutes
- Création de la branche `feat/collecte-images`
- Remplissage de `config.yaml` avec les deux webcams
- Écriture de `scripts/collect.py` :
  - image prise dans la vidéo avec OpenCV
  - si la vidéo ne marche pas : la photo publiée
  - si rien ne marche : « pas de donnée »
  - l'heure enregistrée est celle de la prise de vue
- Écriture des tests de la collecte (caméra en panne simulée)
- Première collecte : 559 images (historique du 3 et du 4 décembre)

### Concepts étudiés
- CI et GitHub Actions
- Pull Request et modèle de PR
- lecture d'une vidéo avec OpenCV (`cv2.VideoCapture`)
- tests avec `monkeypatch` et `tmp_path`

---

## J3 — Lundi 7 décembre

### Travail prévu
- Avoir plus d'images pour Zuccarelli
- Automatiser la collecte

### Travail réalisé
- Ajout du réglage `frames_per_video` :
  - Zuccarelli : 6 images par vidéo (une toutes les 10 secondes)
  - Comédie : 1 image par vidéo
- Les images collectées vont dans `data/raw/collect/`
- Mise à jour des tests (7 tests passent)
- Fichier `.bat` pour lancer la collecte et écrire un fichier `collect.log`

### Concepts étudiés
- planificateur de tâches Windows (`schtasks`)

---

## J4 — <date>

### Travail prévu
- Finir la collecte automatique (tâche planifiée)
- Rédaction des règles de comptage
- Ouvrir la PR `feat/collecte-images`
- Choisir les images du jeu de référence

### Travail réalisé
-

---

## J5 — <date>

### Travail réalisé
-

---

### Bilan semaine 1
-

---

# Semaine 2 — Fine-tuning & application

## J6 — <date>

### Travail réalisé
-

---

## J7 — <date>

### Travail réalisé
-

---

## J8 — <date>

### Travail réalisé
-

---

## J9 — <date>

### Travail réalisé
-

---

## J10 — <date>

### Travail réalisé
-

---

### Bilan semaine 2
-

---

# Semaine 3 — Tests, Docker, conformité & livraison

## J11 — <date>

### Travail réalisé
-

---

## J12 — <date>

### Travail réalisé
-

---

## J13 — <date>

### Travail réalisé
-

---

## J14 — <date>

### Travail réalisé
-

---

## J15 — <date>

### Travail réalisé
-

---

### Bilan semaine 3
-