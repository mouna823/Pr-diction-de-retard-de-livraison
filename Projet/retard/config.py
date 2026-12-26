"""Tous les réglages du projet, au même endroit. Aucun chemin ni nom de colonne ailleurs."""

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --- Données -----------------------------------------------------------------
TARGET = "retard"
TIME_COLUMN = "date_remise"
FEATURES = [
    "distance_km",
    "meme_etat",
    "poids_kg",
    "volume_l",
    "prix",
    "frais_port",
    "nb_articles",
    "delai_preparation_j",
    "marge_relative",  # jours restants / durée récente du transport (2 = le double)
]
# Première version du modèle, gardée pour la comparaison (voir ADR 003)
FEATURES_V1 = [*FEATURES[:-1], "jours_restants"]
# Ce que l'agent (ou son logiciel) envoie à l'API pour une livraison
ENTREES = [*FEATURES_V1, "transport_recent_j"]
# Fenêtre de calcul de la durée récente du transport
JOURS_RECENTS = 30

# Découpage chronologique : on apprend sur le passé, on teste sur le futur.
DEBUT_VALIDATION = "2018-04-01"
DEBUT_TEST = "2018-06-01"
SEED = 42

# --- Coût des erreurs (hypothèses du projet, voir ADR 002) ---------------------
COUT_RETARD_RATE = 60  # DH : geste commercial et réclamation
COUT_FAUSSE_ALERTE = 10  # DH : vérification et message inutiles

# --- Assistant : seuils mesurés avec python -m retard.rag.evaluate --scores -------
SCORE_MIN_OLLAMA = 0.35
SCORE_MIN_GEMINI = 0.70
# Passages donnés au LLM : Gemini en lit plus sans se perdre (ADR 007)
PASSAGES_OLLAMA = 3
PASSAGES_GEMINI = 5


@dataclass(frozen=True)
class Settings:
    """Réglages lus dans les variables d'environnement (fichier .env)."""

    api_key: str | None = field(default_factory=lambda: os.getenv("RETARD_API_KEY"))
    admin_key: str | None = field(default_factory=lambda: os.getenv("RETARD_ADMIN_KEY"))
    # Seuil d'alerte choisi par le coût sur la période de validation (ADR 002)
    threshold: float = field(default_factory=lambda: float(os.getenv("RETARD_SEUIL", "0.23")))
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            o.strip()
            for o in os.getenv("RETARD_CORS_ORIGINS", "http://localhost:5500").split(",")
            if o.strip()
        )
    )
    data_dir: Path = field(
        default_factory=lambda: Path(os.getenv("RETARD_DATA_DIR", ROOT / "data"))
    )
    models_dir: Path = field(
        default_factory=lambda: Path(os.getenv("RETARD_MODELS_DIR", ROOT / "models"))
    )
    logs_dir: Path = field(
        default_factory=lambda: Path(os.getenv("RETARD_LOGS_DIR", ROOT / "logs"))
    )
    index_dir: Path = field(
        default_factory=lambda: Path(os.getenv("RETARD_INDEX_DIR", ROOT / "index"))
    )
    corpus_dir: Path = field(
        default_factory=lambda: Path(os.getenv("RETARD_CORPUS_DIR", ROOT / "corpus"))
    )
    llm_url: str = field(
        default_factory=lambda: os.getenv("RETARD_LLM_URL", "http://localhost:11434")
    )
    llm_model: str = field(default_factory=lambda: os.getenv("RETARD_LLM_MODEL", "qwen2.5:1.5b"))
    embed_model: str = field(
        default_factory=lambda: os.getenv("RETARD_EMBED_MODEL", "qwen3-embedding:0.6b")
    )
    # Avec cette clé, l'assistant utilise Gemini au lieu d'Ollama (ADR 007)
    gemini_key: str | None = field(default_factory=lambda: os.getenv("GEMINI_API_KEY") or None)
    gemini_llm: str = field(
        default_factory=lambda: os.getenv("GEMINI_LLM_MODEL", "gemini-3.1-flash-lite")
    )
    gemini_embed: str = field(
        default_factory=lambda: os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
    )

    @property
    def score_min(self) -> float:
        """Sous ce cosinus, un passage est sans rapport avec la question (un seuil par modèle)."""
        return SCORE_MIN_GEMINI if self.gemini_key else SCORE_MIN_OLLAMA

    @property
    def nb_passages(self) -> int:
        return PASSAGES_GEMINI if self.gemini_key else PASSAGES_OLLAMA

    @property
    def index_path(self) -> Path:
        """Un index par fournisseur : leurs vecteurs ne se comparent pas."""
        return self.index_dir / ("gemini" if self.gemini_key else "ollama")

    @property
    def data_path(self) -> Path:
        return self.data_dir / "livraisons.csv"

    @property
    def model_path(self) -> Path:
        return self.models_dir / "model.joblib"

    @property
    def info_path(self) -> Path:
        return self.models_dir / "model_info.json"

    @property
    def journal_path(self) -> Path:
        return self.logs_dir / "predictions.jsonl"


def get_settings() -> Settings:
    return Settings()
