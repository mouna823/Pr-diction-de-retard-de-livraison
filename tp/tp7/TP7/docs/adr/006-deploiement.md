# ADR 006 : déploiement, mise à jour et retour arrière

La CI construit une image contenant le code et les bibliothèques, puis publie cette image dans GHCR uniquement pour un tag commençant par `v*`. Sur la machine de déploiement, Docker Compose récupère l'image choisie dans `MAINTAI_IMAGE` dans `.env`, tandis que le modèle, les données et les journaux arrivent respectivement par les volumes `models`, `data` et `logs`; la clé API vient aussi du `.env`.

Pour revenir en arrière, il suffit de remplacer `MAINTAI_IMAGE` par l'ancien tag publié, puis d'exécuter `docker compose up -d`; Docker redémarre les services avec l'image précédente sans reconstruire le projet sur le serveur.
