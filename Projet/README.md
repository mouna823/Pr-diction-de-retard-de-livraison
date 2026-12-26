# Prédiction de retard de livraison

ZIDANI Rihabe, LANOUARI Mouna, ESSIFI Aymen et SABIR Houssam, encadrant : AGRAMELAL Fouad.

Quand un colis est remis au transporteur, le système estime son risque d'arriver après la date promise, explique pourquoi, et répond aux questions sur les procédures logistiques.

| Demandé | Où |
|---|---|
| Modèle de ML | `retard/train.py`, `docs/model_card.md` |
| API documentée et sécurisée | `retard/api/`, http://localhost:8000/docs |
| Interface | `ui/app.py`, http://localhost:8501 |
| Tests | `tests/` (65 tests) |
| Docker | `Dockerfile`, `compose.yaml` |
| MLflow et DVC | `retard/tracking.py`, `data/livraisons.csv.dvc` |
| Procédure de déploiement | `docs/deploiement.md`, `.github/workflows/ci.yml` |
| Rapport | `docs/rapport.pdf` |
| Présentation | `docs/soutenance.html`, `docs/soutenance.pdf` |
| Assistant RAG avec sources (optionnel) | `retard/rag/`, `corpus/` |

## Installer (Windows, Python 3.11)

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
pip install -e .
copy .env.example .env
```

Choisissez ensuite deux clés dans `.env`. Sous macOS ou Linux : `python3.11 -m venv .venv`, `source .venv/bin/activate`, `cp .env.example .env`.

## Lancer

Le ZIP livré contient déjà les données et le modèle. Un clone Git ne les contient pas ; pour les fabriquer (téléchargement d'environ 110 Mo) :

```bat
python -m retard.dataset
python -m retard.train
```

L'historique MLflow n'est pas livré : relancer `python -m retard.train` (une dizaine de secondes) le crée sur votre PC.

Puis, dans deux fenêtres :

```bat
uvicorn retard.api.main:app --env-file .env
python -m streamlit run ui/app.py
```

Ouvrez http://localhost:8501 et saisissez la clé `RETARD_API_KEY` de votre `.env`.

Avec Docker : `docker compose up -d --build`.

## Assistant documentaire (optionnel)

Deux possibilités :

- **Gemini (en ligne)** : créez une clé gratuite sur https://aistudio.google.com/apikey et mettez-la dans `.env`, ligne `GEMINI_API_KEY`. Les questions et les passages partent chez Google.
- **Ollama (en local)** : laissez cette ligne vide et installez les deux modèles :

```bat
ollama pull qwen2.5:1.5b
ollama pull qwen3-embedding:0.6b
```

Puis créez l'index et posez une question :

```bat
python -m retard.rag.index
python -m retard.rag.answer "Que faire d'un colis endommagé ?"
```

Relancez ensuite l'API. Sans assistant, tout le reste fonctionne. Les mesures sont dans `docs/adr/007-gemini-ou-ollama.md`.

## Vérifier, mesurer, surveiller

```bat
ruff check .
python -m pytest
python -m retard.evaluation
python -m retard.explain
python -m retard.rag.evaluate
mlflow ui --backend-store-uri sqlite:///mlflow.db
python -m retard.simulate --key <clé> --preparation 6
python -m retard.drift
```

## Versionner les données

```bat
mkdir %USERPROFILE%\dvc-stockage
dvc remote add --local -d stockage %USERPROFILE%\dvc-stockage
dvc add data/livraisons.csv
dvc push
```

## Intégration continue

Ce dossier fait partie d'un dépôt plus large : GitHub n'exécute que les fichiers du dossier `.github/workflows/` placé à la racine. La CI du projet est donc `.github/workflows/ci-projet.yml` à la racine du dépôt ; celle de ce dossier sert si le projet est mis seul dans un dépôt.

## Organisation

```text
retard/        le code : données, modèles, coût, API, assistant
ui/            l'interface
tests/         données, modèle, API, assistant, livraison
corpus/        les procédures (fictives) lues par l'assistant
rag_eval/      les questions de mesure et d'attaque
docs/          étude de conception, décisions (adr/), fiche du modèle, rapport, captures
deploy/        ce qu'il faut sur le serveur, sans le code
```

Données : Olist, https://github.com/olist/work-at-olist-data, licence MIT.
