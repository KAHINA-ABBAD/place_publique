# Architecture

## Schéma

```mermaid
flowchart TD
    A["Webcams Viewsurf<br/>Comédie + Zuccarelli"]
    subgraph PC["Mon PC (en local)"]
        B[Collecte] --> C[Image] --> D[YOLO] --> E[Règles de comptage]
    end
    F["Comptages (CSV)<br/>date, caméra, nombre par classe"]
    G["Tableau de bord<br/>commerçants de la Comédie"]

    A -- "toutes les 5 min<br/>(Planificateur de tâches)" --> B
    E -- "seulement des chiffres" --> F
    F --> G
```

Les images restent sur la machine. Seuls les chiffres en sortent.

## Edge ou cloud : mon choix

Je fais le calcul **en local (edge)**, sur la machine qui récupère les images.
Je n'envoie que les comptages.

| Critère | La question | Ma réponse |
|---|---|---|
| Débit | Le processeur tient-il le besoin calculé, avec de la marge ? | Le besoin est de 2 images toutes les 5 minutes, donc 1 image toutes les 2 min 30. YOLO met environ … s par image sur mon PC (à mesurer). J'ai donc une grande marge. |
| Latence et réseau | Faut-il répondre sur place, même sans connexion ? | Non, pas besoin de temps réel : un chiffre toutes les 5 minutes suffit. Par contre, il faut Internet pour récupérer les images. Si la connexion coupe, je peux rattraper les images perdues avec l'historique Viewsurf (environ 1 jour et demi). |
| Données | Peut-on n'envoyer qu'un comptage plutôt que des images de personnes ? | Oui. Le résultat est un tableau de chiffres, sans image. Les images ne sont pas dans Git et restent sur ma machine. Viewsurf floute déjà les personnes au premier plan. |
| Coût et maintenance | Qui met à jour et surveille chaque machine ? | Moi. Il n'y a qu'une machine. Je surveille le fichier `collect.log`. J'ai déjà eu des coupures quand le PC était sur batterie : la tâche ne se lance pas dans ce cas. En vrai, il faudrait une machine toujours branchée et une alerte quand la collecte s'arrête. Pas de coût cloud. |
| Licence | A-t-on le droit de distribuer ce modèle dans ce produit ? | YOLO (Ultralytics) est sous licence **AGPL-3.0**. Pour un projet d'école en code ouvert, ça va. Pour vendre le produit sans ouvrir le code, il faut une licence entreprise Ultralytics ou un autre modèle sous licence plus libre. Il faut aussi vérifier les conditions d'utilisation des images Viewsurf. |

## Pourquoi pas le cloud

- Il faudrait envoyer des images de personnes sur un serveur.
- Le besoin de calcul est faible, une machine locale suffit.
- Ça ajoute un coût tous les mois.

Le cloud pourrait servir pour le **fine-tuning** : l'entraînement demande plus de calcul que la détection.