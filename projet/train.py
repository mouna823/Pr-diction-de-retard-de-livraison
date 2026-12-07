"""Train and evaluate the delivery delay model."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    precision_recall_curve,
    precision_score,
    recall_score,
)

from data_generator import FEATURE_COLUMNS, save_data
from model import build_pipeline, save_model


def select_threshold(y_true: np.ndarray, probabilities: np.ndarray) -> tuple[float, float, float]:
    precision, recall, thresholds = precision_recall_curve(y_true, probabilities)
    candidates = [
        (float(threshold), float(prec), float(rec))
        for threshold, prec, rec in zip(thresholds, precision[:-1], recall[:-1])
        if prec >= 0.35 and rec >= 0.60
    ]
    if candidates:
        threshold, prec, rec = max(candidates, key=lambda item: 2 * item[2] + item[1])
    else:
        threshold = 0.5
        prec = precision_score(y_true, probabilities >= threshold, zero_division=0)
        rec = recall_score(y_true, probabilities >= threshold, zero_division=0)
    return threshold, prec, rec


def train(data_path: str | Path = "data/deliveries.csv") -> dict:
    data_path = Path(data_path)
    if not data_path.exists():
        save_data(data_path)

    data = pd.read_csv(data_path, parse_dates=["purchase_date"]).sort_values("purchase_date")
    cutoff = data["purchase_date"].quantile(0.80)
    train_data = data[data["purchase_date"] <= cutoff]
    test_data = data[data["purchase_date"] > cutoff]

    X_train = train_data[FEATURE_COLUMNS]
    y_train = train_data["late"]
    X_test = test_data[FEATURE_COLUMNS]
    y_test = test_data["late"]

    model = build_pipeline(FEATURE_COLUMNS)
    model.fit(X_train, y_train)
    train_probabilities = model.predict_proba(X_train)[:, 1]
    test_probabilities = model.predict_proba(X_test)[:, 1]
    threshold, _, _ = select_threshold(y_train.to_numpy(), train_probabilities)
    predictions = (test_probabilities >= threshold).astype(int)

    metrics = {
        "cutoff_date": cutoff.strftime("%Y-%m-%d"),
        "train_rows": len(train_data),
        "test_rows": len(test_data),
        "positive_rate_test": float(y_test.mean()),
        "threshold": threshold,
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "average_precision": float(average_precision_score(y_test, test_probabilities)),
        "brier_score": float(brier_score_loss(y_test, test_probabilities)),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "classification_report": classification_report(
            y_test, predictions, output_dict=True, zero_division=0
        ),
    }

    models_dir = Path("models")
    models_dir.mkdir(parents=True, exist_ok=True)
    save_model(model, models_dir / "delivery_model.joblib")
    (models_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Entraine le modele de retard")
    parser.add_argument("--data", default="data/deliveries.csv")
    args = parser.parse_args()
    print(json.dumps(train(args.data), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
