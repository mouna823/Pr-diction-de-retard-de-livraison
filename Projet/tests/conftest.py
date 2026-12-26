"""Les tests n'utilisent ni les vraies données, ni le vrai modèle, ni Ollama, ni Gemini,
ni les vraies clés."""

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from retard import train
from retard.config import FEATURES, TARGET


def fausses_livraisons(n: int = 3000) -> pd.DataFrame:
    """Des livraisons inventées où le retard dépend de la distance et de la marge."""
    rng = np.random.default_rng(0)
    df = pd.DataFrame(
        {
            "date_remise": pd.date_range("2018-01-01", "2018-08-30", periods=n).normalize(),
            "etat_vendeur": "SP",
            "etat_client": "SP",
            "distance_km": rng.uniform(5, 3000, n),
            "meme_etat": rng.integers(0, 2, n),
            "poids_kg": rng.uniform(0.1, 20, n),
            "volume_l": rng.uniform(1, 80, n),
            "prix": rng.uniform(10, 500, n),
            "frais_port": rng.uniform(5, 60, n),
            "nb_articles": rng.integers(1, 4, n),
            "delai_preparation_j": rng.uniform(0, 10, n),
            "jours_restants": rng.integers(1, 40, n),
            "transport_recent_j": rng.uniform(5, 12, n),
        }
    )
    df["marge_relative"] = df["jours_restants"] / df["transport_recent_j"]
    logit = -1 + df["distance_km"] / 1000 + df["delai_preparation_j"] / 8
    logit += -1.2 * df["marge_relative"] - 0.8 * df["meme_etat"]
    df[TARGET] = (rng.uniform(size=n) < 1 / (1 + np.exp(-logit))).astype(int)
    assert set(FEATURES) <= set(df.columns)
    return df


@pytest.fixture(scope="session")
def dossier(tmp_path_factory):
    """Un dossier temporaire avec des données et un modèle entraîné dessus."""
    racine = tmp_path_factory.mktemp("retard")
    (racine / "data").mkdir()
    fausses_livraisons().to_csv(racine / "data" / "livraisons.csv", index=False)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("RETARD_DATA_DIR", str(racine / "data"))
        mp.setenv("RETARD_MODELS_DIR", str(racine / "models"))
        mp.setattr("sys.argv", ["train", "--sans-mlflow"])
        train.main()
    return racine


@pytest.fixture(autouse=True)
def sans_gemini(monkeypatch):
    """Même si le PC a une clé Gemini, les tests n'appellent jamais Google."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture
def env(dossier, tmp_path, monkeypatch):
    monkeypatch.setenv("RETARD_DATA_DIR", str(dossier / "data"))
    monkeypatch.setenv("RETARD_MODELS_DIR", str(dossier / "models"))
    monkeypatch.setenv("RETARD_LOGS_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("RETARD_INDEX_DIR", str(tmp_path / "index"))
    monkeypatch.setenv("RETARD_API_KEY", "cle-agent")
    monkeypatch.setenv("RETARD_ADMIN_KEY", "cle-admin")
    return tmp_path


@pytest.fixture
def client(env):
    from retard.api.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def livraison() -> dict:
    return {
        "distance_km": 800,
        "meme_etat": False,
        "poids_kg": 1.5,
        "volume_l": 12,
        "prix": 120,
        "frais_port": 20,
        "nb_articles": 1,
        "delai_preparation_j": 2,
        "jours_restants": 15,
        "transport_recent_j": 8,
    }


def faux_embed(textes: list[str]) -> list[list[float]]:
    """Un faux modèle d'embedding : un compteur par mot-clé."""
    cles = ["colis", "retard", "tarif", "batterie", "perdu"]
    return [[t.lower().count(c) + 0.01 for c in cles] for t in textes]
