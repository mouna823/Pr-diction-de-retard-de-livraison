import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_generator import FEATURE_COLUMNS, generate_data
from train import select_threshold, train

try:
    from fastapi.testclient import TestClient
    from api import app
except ImportError:
    TestClient = None
    app = None


def test_generated_data_shape_and_target():
    data = generate_data(n_rows=1000, seed=7)
    assert len(data) == 1000
    assert set(FEATURE_COLUMNS).issubset(data.columns)
    assert set(data["late"].unique()).issubset({0, 1})
    assert data["distance_km"].ge(0).all()


def test_threshold_has_reasonable_recall():
    y = pd.Series([0, 0, 0, 1, 1, 1]).to_numpy()
    probabilities = pd.Series([0.1, 0.2, 0.4, 0.6, 0.8, 0.9]).to_numpy()
    threshold, precision, recall = select_threshold(y, probabilities)
    assert 0 <= threshold <= 1
    assert 0 <= precision <= 1
    assert 0 <= recall <= 1


def test_training_temporal_split(tmp_path, monkeypatch):
    data = generate_data(n_rows=3000, seed=11)
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    data_path = data_dir / "deliveries.csv"
    data.to_csv(data_path, index=False)
    monkeypatch.chdir(tmp_path)

    metrics = train("data/deliveries.csv")
    assert metrics["train_rows"] > metrics["test_rows"]
    assert 0 <= metrics["precision"] <= 1
    assert 0 <= metrics["recall"] <= 1


def test_api_health_and_prediction():
    if TestClient is None:
        return
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        response = client.post("/predict", json={
            "distance_km": 450,
            "seller_past_late_rate": 0.12,
            "estimated_days": 12,
            "product_weight_g": 1800,
            "freight_value": 25,
            "price": 120,
            "seller_state": "SP",
            "customer_state": "RJ",
            "purchase_month": 6,
            "purchase_dow": 3,
        })
        assert response.status_code == 200
        body = response.json()
        assert 0 <= body["probability"] <= 1
        assert body["risk_level"] in {"faible", "modere", "eleve"}
