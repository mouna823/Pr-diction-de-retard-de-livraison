"""Charger le modèle une fois, puis prédire."""

import json
from dataclasses import dataclass

import joblib
import pandas as pd

from retard.config import FEATURES, Settings


@dataclass
class Predictor:
    model: object
    threshold: float
    info: dict

    @classmethod
    def load(cls, settings: Settings) -> "Predictor":
        if not settings.model_path.exists():
            raise FileNotFoundError(
                f"Modèle introuvable : {settings.model_path}. Lancez python -m retard.train"
            )
        info = json.loads(settings.info_path.read_text(encoding="utf-8"))
        return cls(joblib.load(settings.model_path), settings.threshold, info)

    def preparer(self, livraison: dict) -> dict:
        """Calcule la marge relative. Sans durée récente fournie : la dernière connue."""
        recent = livraison.get("transport_recent_j") or self.info["transport_recent_j"]
        return {**livraison, "marge_relative": livraison["jours_restants"] / max(recent, 1)}

    def predict(self, livraison: dict) -> dict:
        ligne = pd.DataFrame([self.preparer(livraison)])[FEATURES]  # l'ordre des colonnes du modèle
        proba = float(self.model.predict_proba(ligne)[0, 1])
        return {
            "probabilite_retard": round(proba, 4),
            "alerte": proba >= self.threshold,
            "seuil": self.threshold,
        }
