"""Charger les données et les découper dans le temps."""

from pathlib import Path

import pandas as pd

from retard.config import DEBUT_TEST, DEBUT_VALIDATION, FEATURES, TARGET, TIME_COLUMN


def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=[TIME_COLUMN])
    manquantes = {TARGET, *FEATURES} - set(df.columns)
    if manquantes:
        raise ValueError(f"Colonnes absentes de {path} : {sorted(manquantes)}")
    return df


def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Entraînement (passé), validation (choix du modèle et du seuil), test (mesure finale)."""
    dates = df[TIME_COLUMN]
    train = df[dates < DEBUT_VALIDATION]
    validation = df[(dates >= DEBUT_VALIDATION) & (dates < DEBUT_TEST)]
    test = df[dates >= DEBUT_TEST]
    return train, validation, test
