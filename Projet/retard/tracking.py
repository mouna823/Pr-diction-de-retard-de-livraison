"""Garder la trace de chaque entraînement dans MLflow."""

import hashlib
from pathlib import Path

import mlflow
import mlflow.sklearn

from retard.config import FEATURES, ROOT

EXPERIMENT = "prediction-retard"


def file_md5(path: Path) -> str:
    """L'empreinte des données : la même que celle du reçu DVC."""
    return hashlib.md5(path.read_bytes()).hexdigest()


def log_run(nom: str, params: dict, metrics: dict, model=None, exemple=None, uri=None) -> str:
    mlflow.set_tracking_uri(uri or f"sqlite:///{ROOT / 'mlflow.db'}")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        dossier = Path(uri.removeprefix("sqlite:///")).parent if uri else ROOT
        mlflow.create_experiment(EXPERIMENT, (dossier / "mlruns").as_uri())
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=nom) as run:
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        if model is not None:
            mlflow.sklearn.log_model(
                model,
                name="model",
                input_example=exemple[FEATURES].astype(float).head(2),
            )
        return run.info.run_id
