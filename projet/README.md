# Projet — Prédiction du retard de livraison

## Présentation

Cette application utilise l'apprentissage supervisé pour estimer, à partir d'informations disponibles avant l'expédition, la probabilité qu'une commande soit livrée après sa date promise.

Elle fournit :

- un pipeline de données reproductible ;
- un modèle de régression logistique avec seuil d'alerte optimisé ;
- une API REST documentée avec FastAPI ;
- un tableau de bord interactif avec Streamlit ;
- des indicateurs de performance hors échantillon ;
- des tests automatisés ;
- une documentation technique et un rapport académique.

Le système est conçu comme un outil d'aide à la décision : les alertes nécessitent toujours une validation humaine et ne déclenchent aucune sanction automatique.

## Équipe

- **ESSIFI Aymene**
- **LANOUARI Mouna**
- **ZIDANI Rihab**

## Résultats obtenus

Sur les données synthétiques reproductibles :

| Indicateur | Résultat |
|---|---:|
| Précision | 37,17 % |
| Rappel | 92,09 % |
| PR-AUC | 0,6008 |
| Seuil d'alerte | 25,71 % |
| Jeu d'entraînement | 16 017 commandes |
| Jeu de test | 3 983 commandes |

> Ces chiffres correspondent au jeu synthétique fourni avec le projet. Ils ne doivent pas être interprétés comme une validation sur les données réelles Olist.

## Architecture

```mermaid
flowchart LR
    A[Générateur / CSV Olist] --> B[Nettoyage et features]
    B --> C[Découpage temporel]
    C --> D[Entraînement]
    D --> E[Artefacts joblib + métriques]
    E --> F[API FastAPI]
    E --> G[Dashboard Streamlit]
    F --> H[Application cliente]
```

## Structure du projet

```text
projet/
├── data_generator.py       Génération des données reproductibles
├── data/deliveries.csv     Jeu de données utilisé
├── model.py                Construction du pipeline ML
├── train.py                Entraînement et évaluation
├── api.py                  Service REST FastAPI
├── app.py                  Tableau de bord Streamlit
├── models/                 Modèle et mesures
├── tests/                  Tests unitaires et fonctionnels
├── RAPPORT_PROJET.md       Rapport professionnel du projet
├── etude-de-conception.md  Étude préalable
└── requirements.txt        Dépendances Python
```

## Installation

```powershell
cd projet
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

## Utilisation

```powershell
py data_generator.py
py train.py
```

Démarrer l'API :

```powershell
py -m uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```

Documentation interactive : <http://127.0.0.1:8000/docs>

Démarrer le tableau de bord dans un second terminal :

```powershell
py -m streamlit run app.py
```

Interface : <http://127.0.0.1:8501>

## Exemple d'appel API

```powershell
$body = @{
  distance_km = 450
  seller_past_late_rate = 0.12
  estimated_days = 12
  product_weight_g = 1800
  freight_value = 25
  price = 120
  seller_state = "SP"
  customer_state = "RJ"
  purchase_month = 6
  purchase_dow = 3
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/predict" -Method Post -ContentType "application/json" -Body $body
```

## Tests

```powershell
py -m pytest -q
```

## Rapport PDF

```powershell
py generate_report.py
```

Le fichier [RAPPORT_PROJET.pdf](RAPPORT_PROJET.pdf) peut être utilisé directement pour une présentation académique.

## Qualité et reproductibilité

- découpage chronologique entre apprentissage et test ;
- contrôle des variables autorisées avant livraison ;
- absence de fuite des dates réelles de livraison ;
- seuil choisi sur les données d'entraînement ;
- paramètres fixes (`seed=42`) ;
- validation des entrées par Pydantic ;
- tests des données, du seuil et du découpage temporel.

## Limites

- le jeu synthétique ne remplace pas les données réelles ;
- l'application n'est pas liée à un système logistique existant ;
- les résultats peuvent dériver dans le temps ;
- les biais géographiques doivent être évalués avant tout usage réel ;
- aucune décision automatique de remboursement ou de pénalité vendeur n'est mise en œuvre.
