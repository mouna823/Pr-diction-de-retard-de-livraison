"""L'API : uvicorn retard.api.main:app --env-file .env  (documentation sur /docs)"""

import json
import logging
import time
from collections import Counter
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from retard import __version__
from retard.api.schemas import ExplicationOut, Livraison, PredictionOut, QuestionIn, ReponseOut
from retard.api.security import Role, require_admin, require_api_key
from retard.config import FEATURES, get_settings
from retard.explain import contributions
from retard.llm import embed, expliquer_panne, llm
from retard.predict import Predictor
from retard.rag.answer import repondre
from retard.rag.index import Index, construire

logger = logging.getLogger("uvicorn.error")
state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Au démarrage : le modèle et l'index sont chargés une seule fois."""
    settings = get_settings()
    state.update(predictor=None, index=None, compteurs=Counter())
    try:
        state["predictor"] = Predictor.load(settings)
    except FileNotFoundError as err:
        logger.warning("%s", err)
    state["index"] = Index.load(settings.index_path)
    yield
    state.clear()


app = FastAPI(
    title="Prédiction de retard de livraison",
    version=__version__,
    description="Probabilité de retard d'un colis à sa remise au transporteur, "
    "explication de l'alerte et assistant documentaire.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(get_settings().cors_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    debut = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - debut) * 1000
    logger.info("%s %s %d %.1f ms", request.method, request.url.path, response.status_code, ms)
    state.get("compteurs", Counter())[str(response.status_code)] += 1
    return response


def log_prediction(entree: dict, sortie: dict) -> None:
    """Une ligne JSON par prédiction, sans aucun identifiant de client ni de commande."""
    chemin = get_settings().journal_path
    chemin.parent.mkdir(parents=True, exist_ok=True)
    ligne = {"date": datetime.now(UTC).isoformat(timespec="seconds")}
    ligne |= {v: float(entree[v]) for v in FEATURES}
    ligne |= {k: sortie[k] for k in ("probabilite_retard", "alerte")}
    with chemin.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ligne) + "\n")


@app.get("/health", tags=["service"])
def health() -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "model_loaded": state.get("predictor") is not None,
        "index_loaded": state.get("index") is not None,
    }


@app.get("/stats", tags=["service"])
def stats() -> dict:
    """Le nombre de réponses par code depuis le démarrage."""
    return {"reponses": dict(state["compteurs"])}


v1 = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])


def get_predictor() -> Predictor:
    if state.get("predictor") is None:
        raise HTTPException(503, "Modèle non chargé : lancez python -m retard.train")
    return state["predictor"]


@v1.post("/predict", tags=["prédiction"])
def predict(livraison: Livraison) -> PredictionOut:
    predictor = get_predictor()
    entree = livraison.model_dump()
    sortie = predictor.predict(entree)
    log_prediction(predictor.preparer(entree), sortie)
    return PredictionOut(**sortie)


@v1.post("/explain", tags=["prédiction"])
def explain(livraison: Livraison) -> ExplicationOut:
    predictor = get_predictor()
    return ExplicationOut(
        **contributions(predictor.model, predictor.preparer(livraison.model_dump()))
    )


@v1.post("/question", tags=["assistant"])
def question(body: QuestionIn, role: Role) -> ReponseOut:
    if state.get("index") is None:
        raise HTTPException(503, "Index absent : lancez python -m retard.rag.index")
    try:
        return ReponseOut(**repondre(body.question, state["index"], embed, llm, role).model_dump())
    except httpx.HTTPError as err:
        raise HTTPException(503, expliquer_panne(err)) from err


@v1.post("/reindex", tags=["assistant"], dependencies=[Depends(require_admin)])
def reindex() -> dict:
    settings = get_settings()
    try:
        index, retirees = construire(settings.corpus_dir, embed)
    except httpx.HTTPError as err:
        raise HTTPException(503, expliquer_panne(err)) from err
    index.save(settings.index_path)
    state["index"] = index
    return {"morceaux": len(index.morceaux), "phrases_retirees": len(retirees)}


app.include_router(v1)
