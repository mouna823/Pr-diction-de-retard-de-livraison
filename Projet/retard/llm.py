"""Les deux appels à l'IA : écrire une réponse, et transformer un texte en vecteur.

Avec GEMINI_API_KEY dans .env : l'API Gemini de Google, en ligne (ADR 007).
Sans cette clé : Ollama, sur le PC ; aucun texte ne sort.
"""

import time

import httpx

from retard.config import get_settings

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def appeler_gemini(modele: str, action: str, corps: dict) -> dict:
    """Une coupure ou une surcharge de Google (503) ne dure pas : on réessaie deux fois."""
    cle = get_settings().gemini_key
    for attente in (1, 3, None):
        try:
            r = httpx.post(
                f"{GEMINI_URL}/{modele}:{action}",
                headers={"x-goog-api-key": cle},  # pas dans l'adresse, qui finit dans les journaux
                json=corps,
                timeout=httpx.Timeout(60, connect=10),
            )
            if r.status_code != 503 or attente is None:
                break
        except (httpx.ConnectError, httpx.ConnectTimeout):
            if attente is None:
                raise
        time.sleep(attente)
    r.raise_for_status()
    return r.json()


def llm(consigne: str, schema: dict) -> str:
    """Le modèle ne peut écrire qu'un JSON qui respecte le schéma ; température 0."""
    s = get_settings()
    if s.gemini_key:
        corps = {
            "contents": [{"role": "user", "parts": [{"text": consigne}]}],
            "generationConfig": {
                "temperature": 0,
                "maxOutputTokens": 1000,
                "responseMimeType": "application/json",
                "responseJsonSchema": schema,
            },
        }
        candidats = appeler_gemini(s.gemini_llm, "generateContent", corps).get("candidates", [])
        morceaux = candidats[0].get("content", {}).get("parts", []) if candidats else []
        return "".join(p.get("text", "") for p in morceaux)  # vide si Google bloque la réponse
    r = httpx.post(
        f"{s.llm_url}/api/generate",
        json={
            "model": s.llm_model,
            "prompt": consigne,
            "format": schema,
            "stream": False,
            "options": {"temperature": 0, "num_predict": 300},
        },
        timeout=180,
    )
    r.raise_for_status()
    return r.json()["response"]


def embed(textes: list[str]) -> list[list[float]]:
    s = get_settings()
    if s.gemini_key:
        demandes = [
            {
                "model": f"models/{s.gemini_embed}",
                "content": {"parts": [{"text": t}]},
                "taskType": "SEMANTIC_SIMILARITY",
            }
            for t in textes
        ]
        sortie = appeler_gemini(s.gemini_embed, "batchEmbedContents", {"requests": demandes})
        return [e["values"] for e in sortie["embeddings"]]
    r = httpx.post(
        f"{s.llm_url}/api/embed", json={"model": s.embed_model, "input": textes}, timeout=180
    )
    r.raise_for_status()
    return r.json()["embeddings"]


def expliquer_panne(err: httpx.HTTPError) -> str:
    """Le message affiché à l'utilisateur quand l'IA ne répond pas."""
    if not get_settings().gemini_key:
        return "Le serveur Ollama ne répond pas"
    code = err.response.status_code if isinstance(err, httpx.HTTPStatusError) else None
    if code == 429:
        return "Limite gratuite de Gemini atteinte : réessayez dans une minute, ou demain"
    if code in (400, 401, 403):
        return f"Gemini refuse la demande ({code}) : vérifiez GEMINI_API_KEY dans .env"
    if code:
        return f"Gemini est surchargé ou en panne ({code}) : réessayez dans une minute"
    return "Gemini ne répond pas : vérifiez la connexion Internet"
