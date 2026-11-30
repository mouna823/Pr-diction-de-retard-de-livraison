# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G2  ·  **Membres :** ESSIFI Aymene ·  **Date :** 30/11/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

.github/workflows/ci.yml

Dernière ligne de `python -m pytest` après la mise en place :

```
50 passed, 2 warnings in 201.22s
```

### Démarrage local et vérification de l'interface

L'API et l'interface ont été lancées localement. Adresses à ouvrir :

- Interface : http://127.0.0.1:8501
- API et documentation : http://127.0.0.1:8000/docs

Ces adresses `127.0.0.1` sont accessibles depuis ce PC uniquement.

Contrôle de l'interface avec le runtime de test Streamlit :

```
HTTP Streamlit : 200
Exceptions Streamlit : 0
Onglets : Données, Prédiction
Relevés : 5000
Taux de panne : 13.6%
Température moyenne : 59.8 °C
```

Prédiction soumise depuis l'onglet « Prédiction » :

```
Température : 72.5 °C ; vibration : 6.1 mm/s ; charge : 85 % ; fonctionnement : 15000 h
Probabilité de panne : 95 %
Résultat : ALERTE (seuil : 0.3)
Exceptions : 0
```

`/health` a répondu `{"status":"ok","model_loaded":true}`.

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: Documents/Aymene-ESSIFI/OneDrive/Session09-tp7/TP7

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: Documents/Aymene-ESSIFI/OneDrive/Session09-tp7/TP7/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: pytest
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            Documents/Aymene-ESSIFI/OneDrive/Session09-tp7/TP7/models/
            Documents/Aymene-ESSIFI/OneDrive/Session09-tp7/TP7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | Non disponible : aucun dépôt distant GitHub configuré dans cette session |
| durée | Non mesurée localement |
| étape en échec | Aucun échec local identifié |
| étapes et job « skipped » | Sur une PR, seule la publication du tag est sautée |
| tests en échec (journal de l'étape rouge) | Aucun : 50 tests passent localement |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Le workflow à l'emplacement `TP/TP7/.github/workflows/ci.yml` serait ignoré : GitHub Actions ne lit que `.github/workflows/ci.yml` depuis la racine du dépôt.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une PR rouge ne doit pas être fusionnée : elle indique qu'au moins un contrôle automatique a échoué et que l'intégration peut casser le modèle, l'API, les tests ou l'image.

## 3. Sprint 2 : surveiller

Trois lignes du journal de l'API locale (même format que `docker compose logs api`) :

```
2026-11-30 10:47:07,720 INFO POST /v1/predict 200 8.4 ms
2026-11-30 10:47:07,729 INFO POST /v1/predict 200 5.7 ms
2026-11-30 10:47:07,740 INFO POST /v1/predict 200 9.1 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":106,"errors":0,"mean_latency_ms":9.3,"by_status":{"200":106}}
```

Les appels ci-dessus ont été vérifiés sur l'API locale, pas avec `docker compose` : le moteur Docker Desktop n'était pas disponible (pipe `dockerDesktopLinuxEngine` absent).

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `python -m maintai.simulate --key <clé-locale> --n 50 --seed 1` | 50 relevés, 10 alertes ; temperature_c 0.02, vibration_mm_s 0.06, load_pct 0.02, runtime_hours 0.12 : aucune dérive | 0 |
| puis plus chauds | `python -m maintai.simulate --key <clé-locale> --n 50 --seed 2 --hotter 15` | 50 relevés, 19 alertes ; temperature_c 1.54 DÉRIVE ; vibration_mm_s 0.01, load_pct 0.06, runtime_hours 0.14 : ok | 1 |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

Run GitHub non disponible dans cette session. Vérification locale : 50 tests réussis ; lint et construction Docker non exécutés ici.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
Non publiée : aucun token/compte GitHub ni tag distant n'est configuré dans cette session.
```

Sur le PC de déploiement (prénom du membre : …), sortie de `docker compose ps` :

```
Non exécutée : moteur Docker indisponible sur ce PC; aucune machine distante n'a été configurée.
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://127.0.0.1:8000/health` | 200 ; `status=ok`, `model_loaded=true` (test local seulement) |
| l'interface Streamlit | `http://127.0.0.1:8501` | HTTP 200, interface testée localement |
| `simulate --url ... --hotter 15` | `http://127.0.0.1:8000` | 50 relevés acceptés; dérive température détectée (essai local seulement) |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
Non exécutée : le moteur Docker n'était pas disponible, donc aucun conteneur de déploiement ne tournait.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

L'écart peut être plus grand si les relevés arrivent sur une fenêtre plus chaude ou plus petite que celle du sprint 2, car la dérive est calculée sur la moyenne reçue divisée par l'écart-type d'entraînement. Le +15 °C reste le signal principal.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `Non publiée : Docker Desktop n'est pas démarré et aucun tag/push GHCR n'a été exécuté.` | À renseigner sur `/docs` | À mesurer |
| version 2 | `ghcr.io/<compte>/maintai:<v2>` | À renseigner sur `/docs` | À mesurer |
| retour arrière | ancien tag remplacé dans `MAINTAI_IMAGE` | À renseigner sur `/docs` | À mesurer |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker, un fichier `.env`, l'image choisie dans `MAINTAI_IMAGE`, ainsi que les dossiers `models/`, `data/` et `logs/` utilisés par Compose. Le modèle n'est pas dans l'image publiée, pas plus que les données ou la clé API ; l'image contient le code MaintAI et ses bibliothèques.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Sur le PC, Docker et GitHub Actions | Kubernetes, local ou cloud | Azure, ressources managées |
| Ce qu'il faut installer ou payer | Python, Docker, MLflow, DVC, compte GitHub | Cluster Kubernetes, Kubeflow, stockage | Abonnement Azure, workspace, calcul |
| Suivi des expériences | MLflow : paramètres, métriques, modèle | Pipelines, composants et metadata Kubeflow | Azure ML : runs, métriques, registres |
| Pipeline d'entraînement planifié | Workflow déclenché sur push/tag/PR | Workflows Kubernetes planifiés ou récurrents | Jobs, pipelines et schedules Azure |
| Mise en service du modèle | Docker/Compose et GHCR | Service Kubernetes ou KServe | Managed endpoints Azure |
| Surveillance | Logs, `/stats`, journal prédictions, dérive | Observabilité Kubernetes/modèles | Monitoring Azure, Application Insights |
| Quand ça vaut la complexité | Pour une petite équipe avec peu de trafic | Multi-services, Kubernetes déjà en place | Organisation Azure, forte exigence managée |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Pour MaintAI aujourd'hui, je recommande MLflow + DVC + Docker + GitHub Actions : elle est suffisante, simple à exploiter et sépare bien code, données, modèle et déploiement. Passer à Kubeflow ou Azure ML devient intéressant si plusieurs équipes, des environnements nombreux, des jobs planifiés, des mises en production fréquentes ou des exigences de gouvernance/comptabilité dépassent cette chaîne légère.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image est téléchargée depuis GHCR via `MAINTAI_IMAGE` dans `.env` ; le modèle arrive séparément dans le volume `models/`, les données dans `data/` et les journaux dans `logs/`. Pour revenir en arrière, il suffit de remplacer le tag dans `MAINTAI_IMAGE` puis de relancer `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie les règles automatiques applicables au build : installation, lint, entraînement, tests et construction Docker. Elle ne garantit ni la qualité réelle du modèle, ni le comportement avec de vraies données, ni les machines/réseaux de production.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Les tags représentent des versions publiables et réversibles ; chaque push produit une validation, tandis que la publication est réservée aux releases explicites.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   Il vient du secret automatique `GITHUB_TOKEN` fourni par GitHub Actions, utilisé via `secrets.GITHUB_TOKEN`.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le niveau modèle : le journal des prédictions puis `python -m maintai.drift` peuvent détecter un changement des entrées, mais une mesure de qualité/accuracy est nécessaire pour confirmer des prédictions fausses sur des labels connus.

## 8. Le rendu Git

- Lien de la pull request : non disponible dans cette session
- La CI est verte sur la pull request : non vérifiable dans cette session
- Le tag `tp7` existe sur GitHub : non vérifiable dans cette session
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non, ces fichiers sont ignorés par `.gitignore` ; le dossier du TP doit être ajouté/commité selon le dépôt distant

## 9. Ce qui reste flou

La validation locale de l'API et de l'interface est terminée. Il reste à compléter les preuves liées à GitHub Actions/GHCR, au lancement Docker/Compose sur un moteur démarré, ainsi qu'à un déploiement accessible depuis un autre PC.
