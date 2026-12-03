# Place Publique

Place Publique compte les personnes et les véhicules visibles sur des webcams
publiques de Montpellier. Toutes les 5 minutes, le système récupère une image,
compte les objets présents avec un modèle YOLO, et enregistre le résultat.
Les chiffres sont affichés sous forme de graphiques dans un site web.

Projet réalisé pour FlowView, dans le cadre du Master 2 Data/IA de La Plateforme.

## Stack
- Python
- YOLO / Ultralytics (détection des objets)
- OpenCV (lecture des images)
- Flask (site web et API)
- Chart.js (graphiques)
- APScheduler (analyse toutes les 5 minutes)
- SQLite (base de données)
- MLflow (suivi des entraînements)
- Google Colab (entraînement du modèle)
- Roboflow (annotation des images)
- Docker (lancement de l'application)
- GitHub Actions (tests automatiques)
- pytest (tests)

## Objectif
Donner à la Ville de Montpellier le nombre de piétons, vélos, trottinettes,
tramways et véhicules présents sur ses espaces publics, heure par heure.

## Webcams
- Mairie - Pont Jean Zuccarelli (Montpellier)
- `<deuxième caméra>` (Montpellier)

## Ce qui est compté
- Piétons, vélos, voitures, camions, bus
- Tramways
- Trottinettes (classe ajoutée en entraînant le modèle)

## Lancer le projet
Avec Docker (disponible au palier 3) :
```bash
docker compose up
```

En local :
```bash
source .venv/Scripts/activate        # PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
flask --app backend.app:create_app run
```

## Documentation
- [docs/evaluation.md](docs/evaluation.md) : précision du comptage et résultats de l'entraînement
- [docs/veille.md](docs/veille.md) : veille technique
- [docs/conformite.md](docs/conformite.md) : RGPD, AI Act et licence
- [docs/architecture.md](docs/architecture.md) : architecture
- [docs/journal_de_bord.md](docs/journal_de_bord.md) : avancement du projet

## Environnement Python
Un seul environnement virtuel (`.venv/`) à la racine du projet.
- `requirements.txt` : dépendances de l'application
- `requirements-dev.txt` : dépendances pour développer (tests, notebooks, MLflow)