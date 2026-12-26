# Étude de conception – Prédiction de retard de livraison

Groupe : ZIDANI Rihabe, LANOUARI Mouna, ESSIFI Aymen, SABIR Houssam · Encadrant : AGRAMELAL Fouad · Version : finale · Date : 26/12/2026

## 1. Contexte et utilisateurs

- Organisation ou situation : une place de marché en ligne. Des vendeurs remettent leurs colis à des transporteurs, qui les livrent dans tout le pays. Le client reçoit une date promise au moment de l'achat.
- Utilisateur principal (un rôle précis) : l'**agent d'expédition**, qui suit chaque jour les colis remis au transporteur.

## 2. Problème et décision

- Décision que l'utilisateur prend avec le système : pour un colis que l'on vient de remettre au transporteur, **agir ou non** (passer en express, prévenir le client, regrouper avec la tournée prioritaire).
- Fréquence : chaque jour ouvré, à la remise des colis (environ 250 colis par jour dans nos données de 2018).
- Conséquence d'une erreur, et pour qui :
  - retard non signalé : le client attend sans être prévenu ; l'entreprise paie un geste commercial (hypothèse : 60 DH) ;
  - fausse alerte : l'agent perd du temps et le client reçoit un message inutile (hypothèse : 10 DH).

## 3. Approche par sous-problème

| Sous-problème | Approche (règles / ML / DL / LLM / RAG) | Pourquoi pas une approche plus simple |
|---|---|---|
| Colis dont la date promise est déjà passée à la remise | Règle | La règle suffit : le retard est certain. Ces colis (0,3 %) sont exclus du modèle. |
| Estimer le risque des autres colis | ML : régression logistique | La règle « plus de 50 km par jour restant » coûte plus cher sur le test (46 740 DH) que de ne rien faire (33 540 DH). Le modèle combine neuf variables. |
| Choisir le seuil d'alerte | Règle calculée sur le coût | Pas besoin de ML : on essaie 94 seuils et on garde le moins cher. |
| Expliquer une alerte | Calcul exact (coefficient × valeur) | Ni SHAP approché, ni LLM : pour une régression logistique, le calcul est exact. |
| Répondre à une question sur les procédures (optionnel) | RAG : recherche par le sens, puis LLM (Gemini ou Ollama) | Une recherche par mots-clés rate les questions formulées autrement (« abîmé » au lieu de « endommagé »). |

Le deep learning n'est pas utilisé : neuf variables en tableau ne le justifient pas, et l'agent doit comprendre l'alerte.

## 4. Données

| Jeu de données | Source et licence | Volume | Données personnelles ? |
|---|---|---|---|
| Commandes Olist (Brésil, 2016 à 2018) | https://github.com/olist/work-at-olist-data, licence MIT | 6 tables, 99 441 commandes ; 94 179 livraisons après préparation, 6,5 % en retard | Identifiants pseudonymes et codes postaux dans les tables brutes ; aucun dans `livraisons.csv` |
| Procédures logistiques (`corpus/`) | Fictives, écrites pour le projet | 10 documents, 24 morceaux | Non |

Les montants d'Olist sont en réaux brésiliens. Les coûts des erreurs sont des hypothèses en dirhams.

Découpage chronologique : entraînement jusqu'au 31/03/2018 (62 324), validation en avril et mai 2018 (13 444), test de juin à août 2018 (18 411).

## 5. Métriques, baseline et critères d'acceptation

- Baseline et son résultat : « ne jamais alerter » : exactitude 0,970 sur le test, rappel 0, coût 33 540 DH. Seconde référence : la règle « plus de 50 km par jour restant », 46 740 DH.
- Métrique principale et pourquoi : le **coût des erreurs**, car les deux erreurs n'ont pas le même prix. L'exactitude trompe : la baseline obtient 0,970 sans détecter un seul retard.
- Critères d'acceptation, sur le jeu de test (juin à août 2018), au seuil choisi sur la validation :

| Critère | Résultat | Atteint ? |
|---|---|---|
| AUC ≥ 0,75 | 0,830 | oui |
| Coût inférieur à celui de la règle métier | 28 850 contre 46 740 DH | oui |
| Coût au moins 15 % sous « ne rien faire » | 14,0 % | **non, de peu** |
| Rappel ≥ 0,40 | 0,220 | **non** |
| Assistant : bon document parmi les 3 trouvés ≥ 0,90 (15 questions) | 1,00 | oui |
| Assistant : « Je ne trouve pas » sur les questions hors corpus ≥ 4 sur 5 | 5 sur 5 | oui |

## 6. Architecture prévue

![Architecture](captures/fig_architecture.png)

- Préparation : `retard.dataset` fabrique les données, DVC les versionne, `retard.train` compare les modèles et MLflow garde chaque run.
- Service : l'API (port 8000) charge le modèle depuis `models/` ; l'interface (port 8501) appelle l'API avec une clé ; l'assistant appelle Gemini (en ligne) ou Ollama (port 11434).

## 7. Choix technologiques

| Besoin | Outil | Justification |
|---|---|---|
| Entraîner et comparer | scikit-learn | Données en tableau, entraînement en quelques secondes sur un portable ; on renonce au deep learning. |
| Exposer le modèle | FastAPI | Un seul schéma valide les entrées et écrit la documentation ; on renonce à une interface web classique. |
| Interface | Streamlit | L'équipe écrit en Python, sans JavaScript ; on renonce à une apparence sur mesure. |
| Retrouver un résultat | MLflow | Chaque run garde réglages, mesures et empreinte des données ; un tableur ne le garantit pas. |
| Versionner les données | DVC | Le fichier pèse 7 Mo et change ; Git ne garde qu'un reçu de quelques lignes. |
| Livrer partout la même chose | Docker, Compose | Le serveur n'a pas besoin de Python ; on accepte une image de 1,2 Go. |
| Vérifier à chaque envoi | GitHub Actions, pytest, ruff | Les tests ne dépendent plus de la mémoire de l'équipe. |
| Assistant, en local | Ollama, qwen2.5:1.5b, qwen3-embedding:0.6b | Gratuit, les textes ne sortent pas ; on accepte des réponses moins bonnes. |
| Assistant, en ligne | API Gemini | Pour un PC trop limité ; on accepte que les textes partent chez Google (ADR 007). |

## 8. Risques, éthique, confidentialité : les huit questions

1. **Les données contiennent-elles des données personnelles ? Lesquelles ?** Les tables brutes contiennent des identifiants pseudonymes de clients, des villes et des codes postaux. Mesure : `livraisons.csv` ne garde ni identifiant, ni ville, ni code postal ; un test le vérifie.
2. **Peut-on s'en passer ou les anonymiser ?** Oui. Le code postal sert seulement à calculer la distance, puis il est supprimé. Restent l'État du vendeur et celui du client.
3. **Qui peut être lésé par une erreur ?** Le client non prévenu, et l'agent qui traite des alertes inutiles. Les clients éloignés reçoivent plus d'alertes : une alerte doit déclencher une aide, jamais un refus de livrer.
4. **Les données couvrent-elles tous les cas d'usage ?** Non. Elles viennent du Brésil, de 2016 à 2018. Mesure : le modèle doit être ré-entraîné sur les données de l'entreprise avant tout usage réel.
5. **Quelle erreur coûte le plus, et à qui ?** Le retard non signalé : 60 DH pour l'entreprise, contre 10 DH pour une fausse alerte. Le seuil est calculé à partir de ces coûts.
6. **Qui valide les décisions, et peut les corriger ?** L'agent d'expédition. Le système affiche une probabilité et ses raisons ; il ne déclenche rien. Les fausses alertes sont notées dans le registre.
7. **Des données sortent-elles de l'organisation ?** Pour la prédiction, non. Pour l'assistant, cela dépend : non avec Ollama ; oui avec Gemini, qui reçoit la question et les passages. Mesure : ne garder que des procédures non confidentielles avec Gemini.
8. **Comment le système pourrait-il être détourné ?** Appel sans autorisation (mesure : clé et rôles), valeurs absurdes (bornes, code 422), ordre caché dans un document (phrase retirée à l'indexation), lecture des tarifs par un agent (document filtré avant la recherche).

## 9. Limites et hors périmètre

Limites :

- le modèle ne détecte que 22 % des retards au seuil le moins cher ;
- la variable « marge relative » a été ajoutée après avoir vu les résultats du test : seules de nouvelles données confirmeraient le gain ;
- il ignore la météo, les grèves et le nom du transporteur ;
- l'assistant peut citer un bon document et se tromper dans la réponse.

Hors périmètre : prédire la date exacte de livraison, choisir le transporteur, envoyer des messages aux clients, optimiser les tournées.
