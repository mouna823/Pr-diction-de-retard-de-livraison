# Rapport de projet

## Prédiction du retard de livraison

**Établissement / Formation :** Projet académique en intelligence artificielle  
**Version :** 1.0 — 7 décembre 2026

### Équipe du projet

| Membre | Rôle principal |
|---|---|
| **ESSIFI Aymene** | Conception, modélisation, traitement des données |
| **LANOUARI Mouna** | Analyse fonctionnelle, qualité des données, validation |
| **ZIDANI Rihab** | API, interface utilisateur, intégration et tests |

---

## Résumé exécutif

Ce projet propose une solution de classification supervisée permettant d'estimer le risque de retard d'une commande avant sa livraison. La solution vise à aider un responsable logistique à prioriser les commandes nécessitant une action préventive.

Le modèle utilise des informations tabulaires légitimes et disponibles au moment de la prise de commande : distance approximative, délai promis, poids, frais de port, état vendeur, état client, période d'achat et historique de retard du vendeur.

L'application comprend un pipeline d'entraînement reproductible, une API FastAPI, un tableau de bord Streamlit et des tests automatisés. Le système n'effectue aucune sanction automatique et conserve une validation humaine.

## 1. Contexte et problème

Dans le commerce électronique, un retard non anticipé dégrade l'expérience client et augmente les réclamations, les remboursements et la perte de confiance. À l'inverse, une alerte injustifiée mobilise inutilement les équipes opérationnelles.

La décision étudiée est donc :

**Une commande a-t-elle un risque suffisamment élevé pour être placée sous surveillance ?**

Ce projet traite un problème de classification binaire :

- `0` : livraison estimée à l'heure ;
- `1` : livraison estimée en retard.

Le coût du faux négatif est considéré comme supérieur au coût du faux positif. Le seuil de décision privilégie donc la détection des retards tout en conservant une précision minimale.

## 2. Utilisateurs concernés

L'utilisateur principal est le responsable des opérations logistiques. Il consulte les probabilités, vérifie les facteurs associés à l'alerte et décide de l'action adaptée :

- contact avec le vendeur ;
- relance du transporteur ;
- surveillance de la commande ;
- communication proactive au client ;
- aucune action si le risque est faible.

## 3. Données

Le projet est conçu pour être compatible avec les données publiques Brazilian E-Commerce Public Dataset by Olist. Les données réelles ne sont pas intégrées dans cette démonstration.

À défaut de données réelles accessibles localement, `data_generator.py` crée un jeu synthétique reproductible. Les données générées respectent une graine fixe (`seed=42`) afin de permettre la reproduction des résultats.

### Variables utilisées

| Variable | Description |
|---|---|
| `distance_km` | Distance vendeur-client |
| `seller_past_late_rate` | Taux historique de retard du vendeur |
| `estimated_days` | Délai annoncé à l'achat |
| `product_weight_g` | Poids du produit |
| `freight_value` | Frais de port |
| `price` | Prix du produit |
| `seller_state` | État du vendeur |
| `customer_state` | État du client |
| `purchase_month` | Mois d'achat |
| `purchase_dow` | Jour de la semaine |

Aucune date réelle de livraison, aucun avis client, aucun identifiant direct ou commentaire textuel n'est utilisé.

## 4. Méthodologie

### 4.1 Prétraitement

- imputation médiane des variables numériques ;
- standardisation des variables numériques ;
- imputation des valeurs catégorielles ;
- encodage one-hot des états ;
- pondération équilibrée des classes pendant l'apprentissage.

### 4.2 Modèle

Une régression logistique est utilisée comme modèle principal. Ce choix garantit :

- une bonne interprétabilité ;
- un entraînement rapide ;
- une probabilité exploitable ;
- une reproductibilité élevée ;
- une infrastructure simple.

### 4.3 Découpage temporel

Le jeu est ordonné chronologiquement. Les 80 % premiers événements servent à l'entraînement et les 20 % derniers à l'évaluation. Cette méthode évite l'utilisation d'informations futures.

### 4.4 Optimisation du seuil

Le seuil n'est pas fixé arbitrairement à 50 %. Il est calculé sur les données d'entraînement avec les contraintes suivantes :

- rappel minimal de 60 % ;
- précision minimale de 35 % ;
- sélection du seuil maximisant le rappel puis la précision.

## 5. Résultats

Résultats obtenus sur le jeu synthétique reproductible :

| Indicateur | Résultat |
|---|---:|
| Nombre de lignes d'entraînement | 16 017 |
| Nombre de lignes de test | 3 983 |
| Taux de retard observé | 31,43 % |
| Précision | 37,17 % |
| Rappel | 92,09 % |
| PR-AUC | 0,6008 |
| Score de Brier | 0,1997 |
| Seuil d'alerte | 25,71 % |

### Matrice de confusion

|  | Prédit à l'heure | Prédit en retard |
|---|---:|---:|
| Réel à l'heure | 782 | 1 949 |
| Réel en retard | 99 | 1 153 |

Sur les données synthétiques, le modèle détecte 92 % des commandes réellement en retard. Cette performance est supérieure à la régression aléatoire, mais nécessite une validation sur les données Olist réelles avant toute utilisation professionnelle.

## 6. Architecture technique

```mermaid
flowchart LR
    A[Données synthétiques / CSV] --> B[Validation des colonnes]
    B --> C[Découpage chronologique]
    C --> D[Prétraitement et régression logistique]
    D --> E[Modèle joblib]
    D --> F[Métriques JSON]
    E --> G[API FastAPI]
    E --> H[Dashboard Streamlit]
    F --> G
    F --> H
```

### Interfaces

- API REST : prédiction individuelle, état de santé et métriques ;
- Swagger : documentation interactive ;
- Streamlit : saisie d'une commande, visualisation du risque et consultation des métriques ;
- pytest : validation automatique du pipeline.

## 7. Qualité et reproductibilité

Les éléments suivants sont intégrés ou prévus :

- versionnement du code ;
- génération déterministe des données ;
- découpage temporel ;
- tests unitaires ;
- séparation des données, du modèle et de l'interface ;
- validation des paramètres d'entrée ;
- export du modèle et des métriques ;
- documentation d'installation.

## 8. Éthique, confidentialité et équité

- les données sont anonymisées ou synthétiques ;
- les identifiants directes ne sont pas utilisés ;
- les états géographiques ne sont pas employés comme motif de sanction ;
- la prédiction reste une recommandation ;
- les vendeurs ne peuvent pas être pénalisés automatiquement ;
- les faux positifs peuvent gêner les vendeurs ;
- les faux négatifs peuvent pénaliser les clients ;
- des analyses par état, période et vendeur sont nécessaires avant mise en production ;
- les alertes doivent être visibles, explicables et annulables.

## 9. Surveillance et maintenance

En production, il faudrait surveiller :

- taux de rappel mensuel ;
- taux de précision mensuel ;
- PR-AUC ;
- proportion de prédictions en classe « retard » ;
- dérive des variables ;
- disponibilité de l'API ;
- erreurs de validation ;
- retours humains sur les alertes.

Un réentraînement est recommandé lorsque les performances se dégradent ou lorsque la distribution des données change durablement.

## 10. Limites

- les données synthétiques ne représentent pas toutes les situations réelles ;
- le jeu Olist est historique et limité au Brésil ;
- les événements météo, grèves et incidents transporteurs ne sont pas modélisés ;
- les caractéristiques déclarées peuvent être incomplètes ou erronées ;
- le modèle ne prévoit pas le nombre exact de jours de retard ;
- aucune intégration avec un ERP ou transporteur réel n'est réalisée.

## 11. Conclusion

Le projet fournit une application complète et reproductible pour la détection du risque de retard de livraison. Les composants data, modèle, API et interface sont séparés, testés et documentés.

Avec des données réelles provenant d'Olist ou d'un ERP, les performances pourraient être améliorées grâce à davantage de variables opérationnelles, une validation croisée temporelle, plusieurs modèles comparés et une analyse d'équité géographique.

---

**Réalisé par :** ESSIFI Aymene — LANOUARI Mouna — ZIDANI Rihab
