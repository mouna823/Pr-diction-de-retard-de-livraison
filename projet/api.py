"""FastAPI service for delivery delay predictions."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from model import load_model, predict_proba


class PredictionInput(BaseModel):
    distance_km: float = Field(ge=0, le=10_000)
    seller_past_late_rate: float = Field(ge=0, le=1)
    estimated_days: int = Field(ge=1, le=90)
    product_weight_g: float = Field(ge=1, le=100_000)
    freight_value: float = Field(ge=0, le=10_000)
    price: float = Field(ge=0, le=100_000)
    seller_state: str = Field(min_length=2, max_length=2)
    customer_state: str = Field(min_length=2, max_length=2)
    purchase_month: int = Field(ge=1, le=12)
    purchase_dow: int = Field(ge=0, le=6)


class PredictionOutput(BaseModel):
    probability: float
    risk_level: Literal["faible", "modere", "eleve"]
    alert: bool
    threshold: float


class BatchPredictionOutput(BaseModel):
    predictions: list[PredictionOutput]


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "delivery_model.joblib"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"

@asynccontextmanager
async def lifespan(application: FastAPI):
    if not MODEL_PATH.exists() or not METRICS_PATH.exists():
        raise RuntimeError("Modele absent. Executez d'abord `py train.py`.")
    application.state.model = load_model(MODEL_PATH)
    application.state.metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    yield
    application.state.model = None
    application.state.metrics = None


app = FastAPI(
    title="API Prediction de retard de livraison",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": hasattr(app.state, "model")}


@app.post("/predict/batch", response_model=BatchPredictionOutput)
def predict_batch(payload: list[PredictionInput]) -> BatchPredictionOutput:
    if not 1 <= len(payload) <= 100:
        raise HTTPException(status_code=422, detail="Le lot doit contenir entre 1 et 100 commandes")
    if not hasattr(app.state, "model"):
        raise HTTPException(status_code=503, detail="Modele indisponible")

    import pandas as pd

    rows = pd.DataFrame([item.model_dump() for item in payload])
    probabilities = predict_proba(app.state.model, rows)
    threshold = float(app.state.metrics["threshold"])
    predictions = []
    for probability in probabilities:
        probability = float(probability)
        if probability >= threshold:
            risk_level = "eleve"
        elif probability >= threshold * 0.7:
            risk_level = "modere"
        else:
            risk_level = "faible"
        predictions.append(PredictionOutput(
            probability=round(probability, 4),
            risk_level=risk_level,
            alert=probability >= threshold,
            threshold=threshold,
        ))
    return BatchPredictionOutput(predictions=predictions)


@app.post("/predict", response_model=PredictionOutput)
def predict(payload: PredictionInput) -> PredictionOutput:
    if not hasattr(app.state, "model"):
        raise HTTPException(status_code=503, detail="Modele indisponible")
    probability = float(predict_proba(app.state.model, pd.DataFrame([payload.model_dump()]))[0])
    threshold = float(app.state.metrics["threshold"])
    if probability >= threshold:
        risk_level = "eleve"
    elif probability >= threshold * 0.7:
        risk_level = "modere"
    else:
        risk_level = "faible"
    return PredictionOutput(
        probability=round(probability, 4),
        risk_level=risk_level,
        alert=probability >= threshold,
        threshold=threshold,
    )


@app.get("/metrics")
def metrics() -> dict:
    if not hasattr(app.state, "metrics"):
        raise HTTPException(status_code=503, detail="Metriques indisponibles")
    return app.state.metrics
