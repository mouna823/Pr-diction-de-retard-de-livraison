"""Les modèles comparés : deux références simples, puis trois modèles appris."""

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from retard.config import SEED


class RegleKmParJour(ClassifierMixin, BaseEstimator):
    """La règle qu'un agent appliquerait à la main : trop de km à faire par jour restant.

    Le « score » est km / (jours restants + 1) / 100 : un seuil de 0,50 veut dire 50 km par jour.
    """

    colonnes = ["distance_km", "jours_restants"]

    def fit(self, X, y):
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        score = (X["distance_km"] / (X["jours_restants"] + 1) / 100).clip(0, 1).to_numpy()
        return np.column_stack([1 - score, score])


def candidates(C: float = 1.0) -> dict:
    return {
        "jamais_de_retard": DummyClassifier(strategy="most_frequent"),
        "regle_km_par_jour": RegleKmParJour(),
        "regression_logistique": Pipeline(
            [("scale", StandardScaler()), ("clf", LogisticRegression(C=C, max_iter=500))]
        ),
        "foret_aleatoire": RandomForestClassifier(
            n_estimators=100, min_samples_leaf=30, n_jobs=-1, random_state=SEED
        ),
        "gradient_boosting": HistGradientBoostingClassifier(
            max_iter=100, learning_rate=0.05, max_leaf_nodes=8, random_state=SEED
        ),
    }
