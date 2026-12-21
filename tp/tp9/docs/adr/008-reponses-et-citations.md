# ADR 008 : réponses de l'assistant et citations

Date : 21/12/2026 · Auteurs : Groupe TP9

## Contexte

L'assistant doit répondre aux questions de maintenance à partir d'un corpus local, citer uniquement les documents consultés et rejeter les questions sans information pertinente. Il doit aussi empêcher les instructions présentes dans les documents de prendre le pas sur les consignes applicatives.

## Mesures et décisions retenues

Les tests automatiques utilisent le seuil `SCORE_MIN = 0.35` avec `k = 3` par défaut. Le seuil a été retenu pour ne donner au LLM que des morceaux suffisamment proches de la question, tout en conservant plusieurs sources candidates pour les formulations variées.

## Options étudiées

1. **Renvoyer les k résultats sémantiques sans seuil** : avantages, plusieurs sources disponibles ; inconvénient, des documents éloignés peuvent être envoyés au modèle.
2. **Filtrer les résultats avec `SCORE_MIN = 0.35`, puis en garder au plus k** : avantage, les hors-corpus sont rapidement identifiés ; inconvénient, une formulation très différente peut être rejetée.
3. **Exiger une citation unique** : avantage, sortie plus simple ; inconvénient, une réponse peut devoir s'appuyer sur plusieurs procédures ou documents.

## Décision

Nous retenons `k = 3`, `SCORE_MIN = 0.35` et une liste de sources vérifiée. Le format de sortie est un objet Pydantic contenant `reponse` et `sources`; `sources` est obligatoire et sans valeur par défaut. Toute source inventée est retirée. Si aucun morceau dépasse le seuil, ou si aucune source vérifiable ne reste, l'assistant rend exactement :

`Je ne trouve pas la réponse dans les documents.`

Les sources sont des noms de fichiers présents parmi les morceaux autorisés au rôle demandé. Elles sont présentées sous la forme `Sources : fichier1.md, fichier2.md`.

## Conséquences

Cette décision limite les hallucinations hors corpus et permet de contrôler les citations. Elle ne garantit pas seule la fidélité sémantique de la phrase produite : une source existante peut être mal interprétée par le LLM. Le contrôle final reste donc une lecture humaine des réponses. Les documents réservés sont exclus avant la recherche, les injections connues sont retirées à l'indexation et les clés déterminent les rôles côté API.
