# Évaluation du comptage

## Ce que mon chiffre mesure
Je compte les objets **présents sur une image**, à un instant donné.
C'est une **occupation**, pas un flux : je ne sais pas combien de personnes sont passées entre deux images.

## Classes
person, bicycle, car, truck, bus, tram, e_scooter

## Règles de comptage

### Règles générales
- Je compte un objet si je peux **reconnaître sa classe** en zoomant sur l'image.
- Un objet coupé au bord de l'image ou caché en partie est compté s'il est reconnaissable.
- Un objet trop petit ou trop flou pour être reconnu n'est pas compté.
- Je ne compte pas les reflets, les affiches, les statues ni les vitrines.

### person
- Toute personne visible : debout, assise, en terrasse, sur un vélo ou une trottinette.
- Je ne compte pas les personnes à l'intérieur d'un véhicule (tram, bus, voiture).

### bicycle
- Tout vélo, avec ou sans cycliste, garé ou en mouvement.
- Un cycliste compte pour **1 person + 1 bicycle**.

### e_scooter
- Toute trottinette électrique, avec ou sans personne dessus, garée ou en mouvement.
- Une personne sur une trottinette compte pour **1 person + 1 e_scooter**.

### car
- Voitures, taxis et petits utilitaires (taille d'une voiture).

### truck
- Camionnettes de livraison, camions et utilitaires plus grands qu'une voiture.

### bus
- Bus de ville et cars.

### tram
- Un tram compte pour **1**, même avec plusieurs voitures.
- Un tram coupé au bord de l'image compte pour 1 s'il est reconnaissable.

### Non comptés
Les motos, les scooters à essence, les animaux et les poussettes ne font pas partie de mes classes.

## Conditions difficiles
Le modèle doit compter dans **toutes les conditions** : jour, nuit, pluie, brouillard, contre-jour, gouttes sur l'objectif, foule.
Ces images font partie du jeu de référence.

Pour chaque image, je note :
- le **moment** : jour ou nuit ;
- la **météo** : sec, pluie ou brouillard.

Je peux ainsi voir dans quelles conditions le modèle se trompe le plus.

## Pas de donnée
Une image est « pas de donnée » seulement si **personne ne peut compter dessus** :
- image noire ou vide (caméra coupée) ;
- image figée ou cassée.

Dans ce cas, je note « pas de donnée » et jamais 0.

## Jeu de référence
- Au moins 100 images, **une seule image par vidéo**.
- Les 2 caméras, de jour et de nuit, avec des météos et des affluences différentes.
- Au moins 50 images comptées à la main avec les règles ci-dessus.
- Les images restent sur mon PC (`data/reference/`, ignoré par Git).
- Mes comptages sont dans `data/reference/verite_terrain.csv` :

| image | camera | moment | meteo | person | bicycle | car | truck | bus | tram | e_scooter |
|---|---|---|---|---|---|---|---|---|---|---|
| comedie_20261211_143000.jpg | comedie | jour | sec | 23 | 2 | 0 | 0 | 0 | 1 | 1 |

- Une fois créé, le jeu de référence **n'est plus modifié**.

## Mesures
Pour chaque classe et chaque image :
- erreur = nombre compté par le modèle − nombre compté à la main

Pour chaque classe :
- **MAE** (erreur absolue moyenne) : de combien le modèle se trompe en moyenne ;
- **biais** (erreur moyenne avec le signe) : positif = le modèle compte trop, négatif = il oublie des objets.

Je calcule aussi la MAE par **caméra**, par **moment** et par **météo**.

Je regarde les **10 images avec la plus grosse erreur**, pour comprendre pourquoi le modèle se trompe.

## Protocole

Je sépare mes images en 3 jeux, **par jour**, pour ne jamais mesurer sur des images déjà vues :

| Jeu | Jours | À quoi il sert |
|---|---|---|
| Fine-tuning | du 3 au 8 décembre + 10 décembre | entraîner le modèle (palier 2) |
| Réglage | 12 décembre (12 images) | choisir le modèle, `imgsz` et `conf` |
| Référence | 9, 11 et 13 décembre | mesurer le résultat final |

Le 10 décembre va dans le fine-tuning parce que j'ai regardé ces images pendant mes premiers tests.

### Choix des réglages
- Je compte les 12 images de réglage à la main **avant** de lancer YOLO.
- Je teste 2 modèles (yolo11s, yolo11m) × 3 tailles (640, 1280, 1920) × 3 seuils (0.15, 0.25, 0.40).
- Je garde, pour chaque caméra, le réglage avec la plus petite erreur moyenne par image.
- Ensuite, je ne change plus les réglages.

### Mesure finale
- Je mesure une seule fois sur le jeu de référence, avec les réglages choisis.
- Je ne modifie pas les réglages après avoir vu ce résultat.

### Limite
- YOLO ne connaît pas la trottinette : avant le fine-tuning, il compte toujours 0 e_scooter.