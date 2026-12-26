# Procédure de déploiement

## Sur votre PC (démonstration)

1. Démarrer Docker Desktop.
2. `copy .env.example .env`, puis choisir deux clés.
3. Vérifier que `models\model.joblib` existe. Sinon : `python -m retard.dataset` puis `python -m retard.train`.
4. `docker compose up -d --build`
5. Ouvrir http://localhost:8501 (interface) et http://localhost:8000/docs (documentation de l'API).
6. Assistant (optionnel) : mettre une clé Gemini dans `.env` (`GEMINI_API_KEY`) ou démarrer Ollama, relancer `docker compose up -d`, puis créer l'index une fois :
   `curl.exe -X POST http://localhost:8000/v1/reindex -H "X-API-Key: <clé admin>"`
7. Arrêter : `docker compose down`

## Sur un serveur, sans le code

1. Sur GitHub : `git tag v1.1.0` puis `git push origin v1.1.0`. La CI teste, construit et publie `ghcr.io/<compte>/retard:v1.1.0`. Rendre le paquet public, ou se connecter à ghcr.io.
2. Copier sur le serveur `deploy/compose.yaml` et `deploy/.env.example` (renommé `.env`), avec `models/` et `data/` à côté (artefact `retard-modele` du run).
3. Dans `.env` : le nom de l'image et deux nouvelles clés.
4. `docker compose up -d`, puis vérifier `http://<serveur>:8000/health` : `"model_loaded": true`.

## Mettre à jour, revenir en arrière

Changer la version sur la ligne `RETARD_IMAGE` du `.env`, puis `docker compose up -d`. Pour revenir en arrière : remettre l'ancienne version et relancer.

## Surveiller

- Le service répond-il ? `/health`
- Les requêtes se passent-elles bien ? `/stats` et `docker compose logs api`
- Les données ressemblent-elles encore à l'entraînement ? `docker compose exec api python -m retard.drift` (code de sortie 1 en cas de dérive)

## En cas de problème

| Symptôme | Solution |
|---|---|
| `"model_loaded": false`, puis 503 | `models/` n'est pas à côté de `compose.yaml` : lancer l'entraînement |
| 401 dans l'interface | la clé saisie diffère de celle de `.env` ; relancer après une modification |
| Port 8000 déjà pris | un autre programme l'utilise : `docker ps`, ou fermer l'ancien uvicorn |
| « Le serveur Ollama ne répond pas » | démarrer Ollama ; `ollama list` doit montrer les deux modèles |
| « Gemini » dans un message d'erreur | clé fausse, quota atteint ou service surchargé : le message le dit ; vérifier `.env` ou réessayer |
| Ollama tourne, mais pas joignable depuis Docker (Linux) | le lancer avec `OLLAMA_HOST=0.0.0.0` |
