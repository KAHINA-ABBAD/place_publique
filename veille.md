# Veille technique : comptage par vidéo (caméras fixes)

*Dernière mise à jour : 15 décembre 2026.*
---

## Q1. Principaux modèles de détection d'objets en vidéosurveillance et compromis vitesse / précision / ressources

### Comparatif des familles de modèles

| Famille | Exemples | Vitesse | Précision (mAP COCO) | Ressources / déploiement | Points forts | Limites | Usage typique en vidéosurveillance |
|---|---|---|---|---|---|---|---|
| **YOLO (CNN, one-stage)** | YOLOv8, YOLO11, **YOLO26** (janvier 2026) | Très rapide. YOLO26n ≈ 1,5 ms sur T4 (TensorRT FP16) selon l'éditeur | YOLO26n > 40 mAP50-95 ; YOLO26x ≈ 57,5 selon l'éditeur | Faible à moyen. YOLO26 est conçu « edge-first » (sans NMS, export simplifié). Annoncé jusqu'à 43 % plus rapide que YOLO11n sur CPU | Meilleur compromis vitesse/précision, écosystème mature (export ONNX, TensorRT, OpenVINO, TFLite), nombreuses tailles (n, s, m, l, x) | Licence Ultralytics (AGPL ou licence commerciale) à vérifier pour un produit vendu ; chiffres éditeur | **Choix par défaut** pour du comptage multi-caméras sur matériel limité |
| **DETR temps réel (transformers)** | RT-DETR, RT-DETRv2, RF-DETR, D-FINE, DEIM | Rapide sur GPU. RT-DETRv2-x ≈ 15 ms (T4) contre ≈ 11,8 ms pour YOLO26x, selon l'éditeur YOLO | RT-DETRv2-x ≈ 54,3 | Plus gourmand en mémoire (surtout à l'entraînement) ; opérateurs d'attention parfois plus difficiles à exporter sur des accélérateurs variés | Sans NMS par conception, bon contexte global, comportement stable en scènes denses | Souvent plus lourd à déployer sur edge ; l'avantage de précision se vérifie sur *vos* données, pas sur COCO | Scènes denses, GPU serveur, si la précision prime sur le coût |
| **Faster R-CNN / Mask R-CNN (two-stage)** | Faster R-CNN ResNet/FPN | Lent (quelques à dizaines d'images/s sur GPU) | Bonne précision de localisation, mais dépassé par les modèles récents à coût égal | Lourd | Robuste, bien compris, utile comme *baseline* ou pour de l'annotation assistée | Trop coûteux pour du multi-flux sur edge | Pré-annotation offline, référence de comparaison |
| **Détecteurs légers (SSD, MobileNet, EfficientDet-Lite, NanoDet)** | SSD-MobileNet, EfficientDet-Lite | Très rapide sur CPU/NPU | Faible à moyenne | Très faible (Coral, Raspberry Pi, microcontrôleurs puissants) | Tournent là où rien d'autre ne tourne | Mauvais sur petits objets et scènes denses | Matériel très contraint, comptage simple de gros objets |
| **Détection de petits objets / grandes images** | Découpage en tuiles (SAHI), modèles à haute résolution | Divise le débit par le nombre de tuiles | Gain net sur personnes/véhicules lointains | Coût × nombre de tuiles | Résout le cas « caméra grand angle, personnes minuscules » | Latence, fusion des doublons aux bords des tuiles | Parkings, grandes places, caméras en hauteur |
| **Suivi (tracking)** | ByteTrack, BoT-SORT, OC-SORT, DeepSORT | Surcoût faible | Non applicable (se mesure en MOTA/IDF1/HOTA) | Faible | Indispensable pour compter des **passages** (lignes virtuelles) sans compter la même personne plusieurs fois | Changements d'identité, occultations | Comptage de flux entrants/sortants |

### Leviers pour tenir sur du matériel limité

| Levier | Effet attendu | Coût / risque |
|---|---|---|
| Modèle plus petit (n/s au lieu de m/l) | Gain de vitesse important | Perte de rappel sur petits objets |
| Quantification INT8 (calibration sur images réelles) | Débit ×2 à ×4 typique selon la cible | Baisse de précision à mesurer ; calibrer sur *vos* scènes |
| Moteur d'inférence dédié (TensorRT, OpenVINO, ONNX Runtime, TFLite) | Gros gain vs PyTorch brut | Dépendance au matériel |
| Réduction de la fréquence d'analyse (1 à 5 images/s suffit souvent pour compter) | Divise la charge par 5 à 25 | Perte de précision si objets rapides |
| Zone d'intérêt (ROI) et résolution adaptée | Moins de pixels à traiter | À régler caméra par caméra |
| Traitement groupé de plusieurs flux (batching) | Meilleure utilisation du GPU | Latence légèrement plus élevée |

### Matériel cible

| Matériel | Ordre de grandeur de capacité | Remarques |
|---|---|---|
| CPU seul (serveur ou mini-PC) | Quelques flux à basse fréquence avec un modèle nano/small | Simple et peu cher, vite limité |
| NVIDIA Jetson (Orin Nano/NX/AGX) | Plusieurs flux avec TensorRT | Référence edge ; consommation 10 à 60 W |
| Accélérateurs NPU/TPU (Hailo, Coral, Intel NPU) | Très efficace énergétiquement | Opérateurs supportés limités, conversion à valider |
| GPU serveur (T4, L4, A-series) | Dizaines de flux | Pertinent si centralisation des flux |

**À retenir :** YOLO (v11/26) est le point de départ le plus pragmatique pour l'edge ; les DETR temps réel valent un benchmark sur vos données ; la vraie décision dépend de la cible matérielle et du nombre de flux, pas du mAP COCO seul.

---

## Q2. Évaluer rigoureusement un modèle sur caméras fixes, et pourquoi un bon mAP ne garantit pas un bon comptage

### Métriques et méthode d'évaluation

| Élément | Définition / pratique | Pourquoi c'est important | Piège courant |
|---|---|---|---|
| **IoU** (Intersection over Union) | Recouvrement entre boîte prédite et boîte réelle | Définit ce qui est un « vrai positif » | Seuil de 0,5 trop permissif pour du suivi précis |
| **Précision / rappel par classe** | Précision = VP/(VP+FP) ; rappel = VP/(VP+FN) | Une moyenne masque les classes faibles (ex. vélos, enfants, poussettes) | Ne regarder que la moyenne globale |
| **mAP@50 et mAP@50-95** | Aire sous la courbe précision-rappel, moyennée sur classes (et seuils IoU) | Métrique standard pour comparer des modèles | Pas conçue pour mesurer une erreur de comptage |
| **Courbe PR et choix du seuil de confiance** | Choisir un seuil par classe selon le coût FP/FN | Le seuil d'exploitation change le comptage plus que le mAP | Utiliser le seuil par défaut (0,25) sans l'étudier |
| **Analyse d'erreurs** | Classer FP/FN : occultations, petits objets, reflets, ombres, nuit, doublons, objets partiellement visibles | Oriente les actions (données, résolution, seuils) | Ne regarder que des scores sans inspecter les images |
| **Découpage par contexte** | Scores par caméra, heure, météo, densité de foule | Révèle les contextes où le modèle casse | Jeu de test non représentatif |
| **Jeu de test isolé par caméra / période** | Séparer train et test **par site ou par période**, pas par image tirée au hasard | Évite la fuite de données (images quasi identiques en caméra fixe) | Split aléatoire : score gonflé artificiellement |
| **Vérité terrain de comptage** | Comptage humain indépendant sur des vidéos échantillonnées (jours/heures variés) | Seule vraie mesure de la performance métier | Se contenter des annotations de boîtes |

### Métriques de comptage (celles qui comptent pour le métier)

| Métrique | Formule / idée | Usage |
|---|---|---|
| **MAE** (erreur absolue moyenne) | Moyenne des \|compté − réel\| | Erreur typique par intervalle |
| **MAPE / erreur relative** | Erreur / valeur réelle | Comparer des sites de fréquentation différente |
| **Biais (erreur signée)** | Moyenne de (compté − réel) | Détecte sur- ou sous-comptage systématique |
| **Erreur cumulée sur la journée** | Écart total sur 24 h | Ce que voit le client dans ses tableaux de bord |
| **Erreur par tranche de densité** | MAE selon faible/moyenne/forte affluence | Les erreurs explosent souvent en forte densité |
| **HOTA / IDF1 / MOTA** (si suivi) | Qualité du suivi et des identités | Pour les comptages de passages |

### Pourquoi un bon mAP ne garantit pas un bon comptage

| Raison | Explication | Contre-mesure |
|---|---|---|
| **Le mAP évalue image par image, le comptage évalue dans le temps** | Une personne détectée sur 90 % des images peut être comptée 0, 1 ou plusieurs fois selon le suivi | Évaluer la chaîne complète (détection + suivi + règle de comptage) |
| **Erreurs qui se compensent ou s'accumulent** | FP et FN peuvent s'annuler en moyenne, ou au contraire biaiser toujours dans le même sens | Mesurer le biais, pas seulement la variance |
| **Pondération différente** | Le mAP intègre tous les seuils de confiance ; le comptage utilise un seul seuil | Optimiser le seuil sur l'erreur de comptage |
| **Objets difficiles sous-représentés dans COCO** | Petits, occultés, de nuit : peu de poids dans le mAP mais énorme impact sur le comptage réel | Jeu de test construit sur vos scènes |
| **Doublons et fragmentation de suivi** | Un même individu qui change d'ID est compté deux fois | Réglage du tracker, zones de comptage, filtres temporels |
| **Dérive de contexte** | Bon mAP à l'instant T, mais plus d'éclairage nocturne / saison / angle modifié | Suivi continu (voir Q6) |
| **Seuil IoU trop souple** | Boîtes imprécises acceptées, mais la position décide du franchissement d'une ligne | Évaluer aussi la précision de localisation |

---

## Q3. Sélection, combinaison et annotation de datasets ; augmentations et adaptation de domaine

### Sélection et combinaison des données

| Source de données | Exemples | Avantages | Limites / précautions |
|---|---|---|---|
| **Datasets publics généralistes** | COCO, Open Images, Objects365 | Volume, préentraînement | Peu de vues de surveillance (angle en plongée, faible résolution) |
| **Datasets personnes / foule / surveillance** | CrowdHuman, WiderPerson, CityPersons, MOT17/MOT20, VisDrone, UA-DETRAC (véhicules), PANDA | Scènes denses, occultations, vues en hauteur | Licences parfois restrictives (recherche uniquement) : à vérifier avant usage commercial |
| **Données propres par client** | Images extraites de caméras réelles | Représentent exactement le contexte | **RGPD** : données personnelles, finalité, durée de conservation (voir Q7) |
| **Données synthétiques** | Moteurs 3D, simulation, génération d'images | Cas rares (nuit, pluie, foule dense) sans enjeu de vie privée | Écart simulation/réel (*sim-to-real gap*) |
| **Données issues de la production (active learning)** | Images à faible confiance, désaccords entre modèles | Enrichit là où le modèle est faible | Nécessite un circuit de relecture et un cadre RGPD |

### Stratégie pour couvrir la variété des clients

| Dimension de variété | Exemples | Approche |
|---|---|---|
| **Site / angle / hauteur** | Entrée magasin, couloir, parking, quai | Jeu de données stratifié par type de site ; garder des sites entiers en test |
| **Éclairage et horaire** | Jour, nuit, contre-jour, éclairage artificiel | Échantillonner à toutes les heures, y compris IR/infrarouge |
| **Météo et saison** | Pluie, neige, brouillard, ombres longues, vêtements d'hiver/d'été | Collecte étalée sur l'année ou augmentation ciblée |
| **Résolution et compression** | 720p à 4K, H.264/H.265, bitrates faibles | Entraîner sur des images recompressées comme en production |
| **Densité** | Quasi-vide à très dense | Suréchantillonner les cas denses |
| **Population / vêtements / accessoires** | Enfants, fauteuils roulants, sacs, parapluies | Vérifier l'équilibre par catégorie (biais, voir Q8) |

### Annotation

| Bonne pratique | Détail |
|---|---|
| **Guide d'annotation écrit** | Règles claires : objets partiels, occultés, reflets, groupes serrés |
| **Pré-annotation par un modèle + correction humaine** | Gain de temps ; surveiller le biais de confirmation |
| **Contrôle qualité** | Double annotation sur un échantillon, calcul d'accord inter-annotateurs |
| **Outils** | CVAT, Label Studio, Roboflow, Encord, V7 (selon préférences et exigences de confidentialité) |
| **Versionnage des données** | DVC, LakeFS, Roboflow versions : un jeu de données = une version traçable |
| **Confidentialité** | Floutage des visages si les images sortent du périmètre, accès restreints, annotateurs liés par contrat |

### Augmentations et adaptation de domaine

| Technique | Cible | Effet sur la robustesse | Remarques |
|---|---|---|---|
| **Photométriques** (luminosité, contraste, teinte, gamma) | Jour/nuit, caméras différentes | Bon | Peu coûteux, à toujours activer |
| **Bruit, flou, compression JPEG/H.264** | Basse qualité, mouvement | Bon | Imiter la chaîne de capture réelle |
| **Météo synthétique** (pluie, brouillard, neige) | Saisons, conditions extrêmes | Moyen à bon | Cohérence visuelle à valider |
| **Géométriques** (échelle, rotation légère, recadrage, perspective) | Angles et hauteurs variés | Bon | Éviter les rotations irréalistes pour caméras fixes |
| **Mosaic / MixUp / Copy-Paste** | Densité, occultations | Bon pour la densité | Peut créer des scènes irréalistes |
| **Résolution multi-échelle** | Personnes lointaines | Bon | Coût d'entraînement |
| **Fine-tuning par site** | Contexte client précis | Très bon | Peu d'images annotées suffisent souvent ; attention à la gestion de multiples modèles |
| **Adaptation de domaine non supervisée** (adaptation de style, pseudo-labels, auto-entraînement) | Nouveaux sites sans annotation | Moyen à bon | Risque de renforcer ses propres erreurs |
| **Modèle de base large + adaptation légère** | Généralisation | Bon | Complexité de déploiement, coût d'inférence |

---

## Q4. Architectures reliant flux vidéo, inférence, base temporelle et frontend

### Modes de traitement

| Mode | Principe | Latence | Avantages | Inconvénients | Cas d'usage |
|---|---|---|---|---|---|
| **Batch périodique** | Récupération d'images ou de segments à intervalle fixe, traitement groupé | Minutes à heures | Simple, économique, tolérant aux pannes (on rejoue) | Pas d'alerte immédiate | Statistiques de fréquentation, rapports |
| **Quasi temps réel** (échantillonnage 1 à 5 images/s) | Flux continu, inférence en continu, agrégation par fenêtre | Secondes | Bon compromis coût/réactivité | Plus de composants à exploiter | Tableaux de bord live, jauge d'affluence |
| **Temps réel strict** | Inférence sur chaque image, décision immédiate | < 1 s | Alertes immédiates | Coût élevé, sensibilité aux pannes | Sécurité, gestion de flux critique |
| **Edge-only** | Inférence sur la caméra ou un boîtier local, seuls les comptages remontent | Secondes | Pas de vidéo qui sort du site (atout RGPD), peu de bande passante | Gestion d'une flotte d'appareils, mises à jour du modèle | Sites nombreux, connexion limitée |
| **Hybride edge + cloud** | Inférence locale, agrégation et analyse centralisées | Secondes à minutes | Équilibre confidentialité/centralisation | Complexité d'orchestration | Cas général multi-clients |

### Chaîne type et rôle des composants

| Étape | Technologies courantes | Rôle | Point de vigilance |
|---|---|---|---|
| **Capture du flux** | RTSP, ONVIF, WebRTC, HLS, GStreamer, FFmpeg | Récupérer les images | Reconnexions, dérive d'horloge, codecs |
| **Pré-traitement / décodage** | FFmpeg, NVDEC, DeepStream | Décoder, redimensionner, échantillonner | Le décodage consomme souvent plus que l'inférence |
| **File de messages** | Kafka, RabbitMQ, NATS, Redis Streams, MQTT (edge) | Découpler producteurs et consommateurs, absorber les pics | Dimensionnement, politique de rétention |
| **Service d'inférence** | Triton Inference Server, TorchServe, BentoML, FastAPI + ONNX Runtime, DeepStream | Exécuter le modèle | Mise à l'échelle GPU, batching dynamique |
| **Post-traitement / suivi / comptage** | ByteTrack, règles de franchissement de ligne | Transformer détections en comptages | État du tracker à persister en cas de redémarrage |
| **Base temporelle** | TimescaleDB, InfluxDB, ClickHouse, Prometheus (métriques) | Stocker comptages agrégés | Politique de rétention, agrégats continus |
| **API / backend** | REST, GraphQL, WebSocket, SSE | Exposer les données | Authentification, isolation par client |
| **Frontend** | Grafana, React + librairies de graphiques, Superset, Metabase | Afficher | Rafraîchissement, droits d'accès |
| **Observabilité** | Prometheus, Grafana, OpenTelemetry, Loki | Surveiller santé et qualité | Alertes sur flux coupé, FPS, latence |

### Effets sur scalabilité et tolérance aux pannes

| Choix d'architecture | Scalabilité | Tolérance aux pannes | Compromis |
|---|---|---|---|
| **Monolithe** (un process fait tout) | Limitée (verticale) | Faible (panne unique) | Très simple à démarrer |
| **Microservices + file de messages** | Bonne (horizontale, par composant) | Bonne (tampon, relecture) | Complexité opérationnelle |
| **Inférence centralisée (cloud/serveur GPU)** | Bonne, mutualisation des GPU | Dépend du réseau et des flux entrants | Bande passante, vidéo qui quitte le site |
| **Inférence en edge** | Linéaire avec le nombre de sites | Autonomie locale : continue sans réseau | Maintenance de flotte, hétérogénéité du matériel |
| **Mise en tampon locale + envoi différé** | Lisse les pics | Évite la perte de données lors de coupures | Données plus tardives |
| **Écritures idempotentes + horodatage source** | Permet la relecture sans doublons | Reprise propre après incident | Discipline de conception |
| **Agrégation tôt dans la chaîne** (comptage par minute, pas par image) | Réduit fortement le volume stocké | Moins de données à rejouer | Perte du détail fin |
| **Supervision et dégradation maîtrisée** | Réduit la fréquence d'analyse si surcharge | Évite l'effondrement complet | Qualité temporairement moindre |

---

## Q5. Outils et pratiques MLOps pour un cycle de vie maîtrisé du modèle

| Domaine | Outils | Pratique clé | Bénéfice |
|---|---|---|---|
| **Suivi d'expériences** | MLflow, Weights & Biases, Neptune, ClearML, TensorBoard | Tracer hyperparamètres, métriques, jeu de données, commit, environnement pour chaque run | Reproductibilité, comparaison |
| **Versionnage du code** | Git (GitHub/GitLab), revues de code | Branches, pull requests, tags de release | Traçabilité |
| **Versionnage des données** | DVC, LakeFS, Delta Lake, versions Roboflow | Un modèle est toujours lié à une version précise du dataset | Reproduire un entraînement 6 mois plus tard |
| **Registre de modèles** | MLflow Model Registry, W&B Registry, Hugging Face Hub, registre OCI/S3 | États *staging → production → archivé*, métadonnées, métriques d'évaluation | Promotion contrôlée, retour arrière |
| **Pipelines d'entraînement** | Kubeflow, Airflow, Prefect, Dagster, ZenML, Metaflow, DVC pipelines | Étapes déclaratives, relançables | Automatisation, ré-entraînement planifié |
| **Environnements reproductibles** | Docker, lockfiles (uv, poetry, conda-lock), seeds fixés | Images figées, versions de drivers/CUDA documentées | Évite le « ça marchait chez moi » |
| **CI/CD** | GitHub Actions, GitLab CI, Jenkins, Argo CD / Flux (GitOps) | Tests automatiques à chaque commit, build d'images, déploiement progressif | Livraison fiable |
| **Tests logiciel** | pytest, tests unitaires du pré/post-traitement | Couvrir règles de comptage, conversion de formats | Détection de régressions |
| **Tests de données** | Great Expectations, Pandera, Deepchecks, Evidently | Valider schéma, distributions, qualité d'annotation | Bloque les datasets corrompus |
| **Tests de modèle** | Jeu de test figé « gold », tests par tranche (nuit, densité, caméra), tests de non-régression | Seuils minimaux à respecter pour promouvoir | Empêche de déployer un modèle pire sur un contexte critique |
| **Tests de performance** | Benchmarks de latence/débit sur le matériel cible | Mesure sur Jetson/CPU réels, pas sur le poste de dev | Évite les mauvaises surprises |
| **Packaging et export** | ONNX, TensorRT, OpenVINO, TFLite, signatures et checksums | Artefact immuable et vérifié | Déploiement identique partout |
| **Déploiement progressif** | Canary, blue/green, shadow mode (nouveau modèle tourne en parallèle sans impacter) | Comparer ancien et nouveau sur le trafic réel | Réduit le risque |
| **Supervision en production** | Prometheus, Grafana, Evidently, WhyLabs, Arize | Métriques techniques (FPS, latence) et de qualité (distribution des confiances) | Détection précoce (voir Q6) |
| **Gouvernance et documentation** | Model cards, datasheets, journal des décisions | Documenter données, limites, usages interdits | Conformité AI Act / RGPD, audit |

**Cycle cible :** `données versionnées → entraînement tracé → évaluation par tranches → registre → déploiement shadow/canary → supervision → ré-entraînement déclenché`.

---

## Q6. Détecter la dérive de données ou de concept et déclencher un ré-entraînement

### Types de dérive

| Type | Définition | Exemple en comptage | Détectable sans vérité terrain ? |
|---|---|---|---|
| **Dérive des données (covariate shift)** | Les entrées changent (P(X)) | Nouvelle saison, éclairage, caméra remplacée, angle modifié | Oui |
| **Dérive de concept** | La relation entrée-sortie change (P(Y\|X)) | Nouveaux types d'objets (trottinettes, vélos cargos), nouveau comportement des gens | Difficile, il faut un contrôle humain |
| **Dérive des étiquettes (prior shift)** | La répartition des classes change | Plus de vélos qu'avant | Partiellement |
| **Dérive technique** | Dégradation du capteur ou du flux | Objectif sale, flou, caméra déplacée, compression modifiée | Oui |

### Signaux de détection

| Signal | Comment le mesurer | Ce que cela révèle | Seuil / déclencheur type |
|---|---|---|---|
| **Statistiques d'image** | Luminosité, contraste, netteté, histogramme de couleurs, résolution | Changement d'éclairage, flou, objectif encrassé | Écart vs référence (z-score, PSI) |
| **Embeddings** | Distance entre embeddings d'images actuelles et de référence (MMD, distance de Mahalanobis, Wasserstein) | Changement de scène plus subtil | Seuil calibré sur l'historique |
| **Distribution des scores de confiance** | Moyenne et quantiles des confiances ; test KS | Le modèle « hésite » davantage | Baisse persistante |
| **Taux de détection par classe / par zone** | Détections moyennes par heure vs profil habituel | Caméra bougée ou masquée, objets non détectés | Écart au profil horaire |
| **Cohérence des comptages** | Comparaison avec capteurs de référence (compteur physique, tickets de caisse, comptage manuel échantillonné) | Biais de comptage | Écart relatif > seuil sur N jours |
| **Cohérence temporelle** | Variations brutales, zéros prolongés, valeurs figées | Flux coupé ou image gelée | Règles simples + alertes |
| **Désaccord entre modèles** | Comparer le modèle de production à un modèle plus gros (« teacher ») sur échantillon | Estimer l'erreur sans étiquettes | Taux de désaccord |
| **Audit humain échantillonné** | Relecture d'un échantillon d'images par semaine | Vérité terrain régulière | Taux d'erreur mesuré |
| **Retours clients** | Réclamations et écarts signalés | Dérive visible métier | Traitement systématique |

### Outils

| Outil | Usage |
|---|---|
| Evidently, NannyML, Alibi Detect, WhyLabs, Arize, Deepchecks | Détection de dérive de données et de performance |
| Prometheus + Grafana | Métriques techniques et alertes |
| Tests statistiques (KS, PSI, chi², MMD) | Comparaison de distributions |

### Quand et comment déclencher un ré-entraînement pertinent

| Étape | Règle pratique |
|---|---|
| **1. Distinguer incident technique et dérive réelle** | Vérifier d'abord caméra, flux, éclairage, configuration avant de toucher au modèle |
| **2. Confirmer par la vérité terrain** | Un signal de dérive seul ne justifie pas un ré-entraînement : valider l'impact sur l'erreur de comptage |
| **3. Collecter les cas problématiques** | Échantillonnage par active learning (faible confiance, désaccords) |
| **4. Annoter et enrichir** | Ajouter ces cas au dataset versionné, sans supprimer les anciens (éviter l'oubli) |
| **5. Ré-entraîner** | Fine-tuning à partir du modèle courant ou ré-entraînement complet selon l'ampleur |
| **6. Évaluer par tranches** | Mieux sur le nouveau contexte **et** pas de régression ailleurs |
| **7. Déployer progressivement** | Shadow mode, puis canary, puis généralisation, avec retour arrière prêt |
| **Déclencheurs combinés** | Dérive détectée **ET** erreur de comptage au-dessus du seuil **ET** données suffisantes ; en complément, une revue périodique (trimestrielle ou saisonnière) |

---

## Q7. RGPD et AI Act : qualification d'un système de comptage par vidéo, obligations et pratiques techniques

### Qualification juridique

| Cadre | Qualification d'un comptage par vidéo | Conséquence |
|---|---|---|
| **RGPD** | Filmer des personnes est un traitement de données personnelles, même si le but final est un simple nombre. L'analyse automatisée des images pendant le traitement relève du RGPD tant que des personnes sont filmées et analysées | RGPD applicable à l'étape d'analyse, même si seul un chiffre agrégé est conservé |
| **RGPD, données biométriques (art. 9)** | Le comptage seul n'identifie pas et n'extrait pas de gabarit biométrique : en principe pas de donnée biométrique. La CNIL rappelle que toute caméra intelligente n'est pas forcément biométrique. Attention aux fonctions annexes (ré-identification, reconnaissance faciale, estimation d'âge) | Bien documenter ce que le système ne fait pas ; désactiver les fonctions biométriques |
| **Droit français (lieux ouverts au public)** | Le code de la sécurité intérieure encadre la vidéoprotection dans les lieux ouverts au public ; le maximum légal d'enregistrement des images est d'un mois | Autorisation préfectorale selon le cas pour la vidéoprotection ; le comptage seul est à qualifier selon le dispositif |
| **AI Act, pratiques interdites (art. 5)** | Applicable depuis février 2025. Un comptage anonyme n'est pas en soi une pratique interdite ; sont visés notamment l'identification biométrique à distance en temps réel par les forces de l'ordre (avec exceptions), l'inférence d'émotions au travail, etc. | Vérifier qu'aucune fonction ne bascule dans ces catégories |
| **AI Act, haut risque (annexe III)** | Le comptage de personnes n'est pas listé en soi. Peuvent entrer en jeu : identification/catégorisation biométrique, reconnaissance d'émotions, gestion d'infrastructures critiques (composants de sécurité) | Si haut risque : exigences applicables à partir du **2 décembre 2027** (annexe III) et du 2 août 2028 (annexe I), selon le règlement (UE) 2026/1744 « omnibus numérique IA », entré en vigueur le 27 juillet 2026 |
| **AI Act, transparence (art. 50) et culture IA (art. 4)** | Obligations d'information pour certains systèmes (émotions, catégorisation biométrique) ; compétences du personnel (obligation maintenue sous une forme allégée par l'omnibus) | Former les équipes, informer le cas échéant |

### Obligations RGPD à documenter

| Obligation | Contenu pour un système de comptage | Remarques / sources |
|---|---|---|
| **Finalité précise** | Ex. : mesurer la fréquentation pour optimiser des ressources ; pas de finalité de contrôle individuel | Pas de réutilisation pour d'autres finalités sans nouvelle analyse |
| **Base légale** | Le plus souvent l'**intérêt légitime** (art. 6.1.f) avec mise en balance documentée ; mission d'intérêt public pour les collectivités selon le cas | La CNIL précise que l'intérêt légitime ne doit pas créer de déséquilibre manifeste avec les attentes raisonnables des personnes ; la CNIL a par exemple jugé l'intérêt légitime non mobilisable pour certaines caméras touristiques (janvier 2026) |
| **Minimisation et proportionnalité** | Ne traiter que ce qui est nécessaire pour le comptage | Éviter les capacités inutiles (identification, suivi individuel prolongé) |
| **AIPD (analyse d'impact)** | Fortement recommandée, souvent obligatoire pour de la vidéo analytique à grande échelle ou en espace public | Associer le DPO |
| **Transparence / information** | Panneaux d'information visibles, mentions complètes (responsable, finalité, durée, droits, contact, réclamation CNIL) | Information adaptée au dispositif |
| **Droit d'opposition** | À rendre effectif, ou à écarter par un texte spécifique si l'opposition est impraticable (art. 23 RGPD) | Sujet central du positionnement CNIL sur les caméras « augmentées » : la CNIL constate que les personnes ne peuvent souvent pas s'opposer à l'analyse de leurs images |
| **Durées de conservation** | Pas de stockage vidéo au-delà du nécessaire ; seuls les comptages agrégés conservés | Maximum légal d'un mois pour les images en vidéoprotection |
| **Sécurité** | Chiffrement, contrôle d'accès, journalisation, cloisonnement par client | Art. 32 RGPD |
| **Rôles et contrats** | Qualification responsable de traitement / sous-traitant, contrats (art. 28) | Important pour un prestataire qui déploie chez des clients |
| **Salariés** | Information individuelle, consultation du CSE, proportionnalité (si des salariés sont filmés) | Droit du travail en complément |
| **Réutilisation des données pour entraîner le modèle** | Finalité distincte, à justifier, information et base légale propres | Point souvent négligé |
| **Registre des traitements** | Mention du traitement et de ses mesures | Obligation générale |

### Pratiques techniques qui aident à la conformité

| Pratique | Effet sur la conformité | Limite |
|---|---|---|
| **Traitement en edge, sans sortie de la vidéo** | Les images ne quittent pas le site ; réduit l'exposition | L'analyse reste un traitement de données personnelles |
| **Aucun enregistrement vidéo (traitement en mémoire)** | Pas de conservation d'images, risque réduit | Rend l'exercice du droit d'opposition difficile |
| **Agrégation immédiate** (comptage par minute ou par heure) | Seules des données anonymes ou agrégées sont stockées | Vérifier que l'agrégation est réellement anonyme (petits effectifs, ré-identification possible) |
| **Pas d'identifiant persistant** | Les identifiants de suivi sont éphémères, supprimés après franchissement de ligne | Un suivi long reste plus intrusif |
| **Floutage ou masquage précoce** (visages, plaques) | Protège les images si certaines sont conservées (annotation, débogage) | Floutage imparfait ; pas une anonymisation en soi |
| **Zone d'intérêt limitée** | Ne filme et n'analyse que ce qui est nécessaire (masquage de zones privées) | Réglage site par site |
| **Désactivation des fonctions sensibles** | Pas de reconnaissance faciale, d'âge, de genre, d'émotion | À prouver par la conception et la documentation |
| **Privacy by design et by default** | Paramètres protecteurs par défaut, journalisation des accès | À documenter dans l'AIPD |
| **Jeu de données d'entraînement encadré** | Durée limitée, accès restreints, suppression après usage | Nécessite des processus clairs |
| **Information active du public** | Pictogrammes et panneaux explicites sur le comptage | Peut ne pas suffire si l'opposition est impossible |
| **Documentation et audit** | Model card, AIPD, journal des décisions, tests de conformité | Mise à jour continue |

**Point d'attention.** La CNIL a rappelé que les personnes ne peuvent généralement pas s'opposer à l'analyse de leurs images quand les algorithmes ne conservent pas les images, d'où l'importance, pour les caméras augmentées en espace public, de **vérifier le cadre légal applicable avant tout déploiement**. L'application du droit français pour la puissance publique est plus restrictive que pour le privé.

---

## Q8. Enjeux éthiques du comptage automatisé dans l'espace public et mesures de conception

| Enjeu éthique | Description du risque | Exemple concret | Mesures de conception / de gouvernance |
|---|---|---|---|
| **Surveillance de masse et glissement de finalité** (*function creep*) | Un dispositif de comptage devient un outil de surveillance (suivi, identification, détection de comportements) | Un logiciel d'analyse vidéo qui reçoit après mise à jour une fonction de reconnaissance faciale (cas constaté par la CNIL sur un logiciel d'analyse vidéo utilisé par des services de l'État) | Limiter techniquement le système au comptage ; fonctions biométriques désactivées et non activables ; audit des mises à jour ; engagement contractuel de finalité |
| **Effet dissuasif sur les libertés** (*chilling effect*) | Les personnes modifient leur comportement (manifestation, fréquentation de lieux sensibles) | Comptage de participants à un rassemblement | Éviter les usages sur rassemblements politiques/religieux ; périmètre d'usage défini publiquement |
| **Biais et inégalités de performance** | Le modèle compte moins bien certaines personnes (enfants, fauteuils roulants, peaux foncées en basse lumière, vêtements traditionnels, groupes serrés) | Sous-comptage de familles avec poussettes | Évaluation par sous-groupes  ; datasets équilibrés ; transparence sur les limites ; tolérances d'erreur communiquées |
| **Réutilisation des données** | Images ou comptages réutilisés pour une autre finalité (publicité, ressources humaines, sécurité) | Les données d'entraînement conservées indéfiniment | Finalités déclarées et limitées ; durées strictes ; interdiction contractuelle de réutilisation ; séparation entre données d'exploitation et d'entraînement |
| **Opacité et absence de consentement réel** | Les personnes ignorent être analysées et ne peuvent pas s'opposer | Caméras « invisibles » intégrées à l'existant | Information claire (panneaux, site web) ; mécanisme d'opposition quand c'est faisable ; consultation des parties prenantes |
| **Qualité et sur-confiance dans les chiffres** | Décisions publiques ou commerciales fondées sur des comptages erronés | Fermeture d'un service sur la base d'un comptage biaisé | Publier l'incertitude ; validation par comptage manuel ; revue périodique |
| **Sécurité et détournement** | Fuite ou accès illégitime aux flux ou aux données | Piratage de caméras | Chiffrement, moindre privilège, cloisonnement, journalisation, tests d'intrusion |
| **Responsabilité et redevabilité** | Personne ne répond des erreurs ou des abus | Chaîne fournisseur / intégrateur / client floue | Rôles contractuels clairs ; registre ; point de contact ; mécanisme de réclamation |
| **Impact environnemental** | Calcul, stockage et énergie | Multiplication de flux analysés en continu | Fréquence d'analyse adaptée ; modèles légers ; edge efficient |
| **Légitimité démocratique** | Déploiement sans débat dans l'espace public | Installation par une collectivité sans concertation | Concertation, transparence, évaluation indépendante, clauses de réexamen |

### Principes de conception qui limitent ces risques

| Principe | Traduction technique |
|---|---|
| **Minimisation** | Ne détecter que les classes nécessaires ; résolution et fréquence minimales |
| **Anonymisation à la source** | Traitement en edge, aucune vidéo exportée, agrégation immédiate |
| **Limitation de finalité par conception** | Pas d'API ou de stockage permettant du suivi individuel ; fonctions sensibles absentes du code déployé |
| **Transparence** | Documentation publique, model card, panneaux, canal de contact |
| **Évaluation d'impact et équité** | AIPD, tests par sous-groupes, revue éthique avant déploiement |
| **Contrôle humain et réversibilité** | Possibilité de désactiver, auditer et retirer le système ; supervision humaine des alertes |
| **Gouvernance** | Charte d'usage, comité d'éthique ou référent, audits périodiques |

---

## Sources principales consultées

- Ultralytics / arXiv : *YOLO26: Key Architectural Enhancements and Performance Benchmarking for Real-Time Object Detection* (arXiv 2509.25164) et analyse comparative YOLO26 (arXiv 2601.12882) ; comparatifs Ultralytics YOLO26 vs RT-DETRv2 (docs.ultralytics.com). *Chiffres fournis par l'éditeur.*
- Parlement européen (OEIL, procédure 2025/0359(COD)), Conseil de l'UE, analyses DLA Piper et IAPP sur le **Digital Omnibus sur l'IA** (règlement (UE) 2026/1744, entré en vigueur le 27 juillet 2026) ; synthèse donneespersonnelles.fr.
- CNIL : *Caméras dites « augmentées » dans les espaces publics : la position de la CNIL* (2022) ; *Caméras touristiques* (janvier 2026) ; contrôles sur les logiciels d'analyse vidéo (BriefCam) ; fiche sur les caméras augmentées aux caisses automatiques.

## Pistes de suivi de veille

| Sujet | Fréquence | Où surveiller |
|---|---|---|
| Nouvelles versions YOLO / RT-DETR / RF-DETR | Mensuelle | Releases GitHub, blog Ultralytics, Hugging Face |
| AI Act : lignes directrices de la Commission (haut risque, transparence) | Trimestrielle | Commission européenne, AI Office, CNIL |
| Positions et sanctions CNIL sur la vidéo augmentée | Trimestrielle | cnil.fr (actualités, sanctions) |
| Outils MLOps et détection de dérive | Trimestrielle | Docs MLflow, Evidently, Hugging Face |
