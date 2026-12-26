# ADR 006 – Image Docker et déploiement

**Décision.** L'image contient le code et les bibliothèques. Le modèle arrive par un volume en lecture seule, les clés par `.env`. La même image sert l'API et l'interface. Un tag `v*` publie l'image ; la version en service est une ligne du `.env` du serveur.

**Pourquoi.** Le modèle change plus souvent que le code : on le remplace sans reconstruire. Une image se partage : elle ne doit contenir aucun secret. Revenir en arrière, c'est remettre l'ancienne ligne et relancer (moins de 2 secondes pour recréer les conteneurs dans notre essai local).

**Ce que l'on accepte.** Il faut livrer l'image **et** le modèle ; l'image pèse 1,2 Go.
