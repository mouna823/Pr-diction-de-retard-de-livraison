# ADR 004 – Sécurité de l'API

**Décisions.**

- La clé voyage dans l'en-tête `X-API-Key`, jamais dans l'URL, qui est enregistrée dans les journaux.
- Deux rôles : l'agent prédit et pose des questions ; l'administrateur peut aussi réindexer et lire les tarifs. Sans clé : 401. Droit insuffisant : 403.
- Les clés sont dans `.env`, ignoré par Git et par Docker.
- CORS : une liste d'origines dans `.env`, pas `*`.
- Entrées bornées par Pydantic, champs inconnus refusés, questions limitées à 500 caractères.
- Le journal ne contient ni clé ni identifiant.

**Ce que l'on accepte.** Pas de limite de débit ni de HTTPS dans le projet : à ajouter avec un serveur frontal (nginx, Caddy) avant une mise en ligne.
