"""Reproducible synthetic data generator for the delivery delay demonstrator."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


FEATURE_COLUMNS = [
    "distance_km",
    "seller_past_late_rate",
    "estimated_days",
    "product_weight_g",
    "freight_value",
    "price",
    "seller_state",
    "customer_state",
    "purchase_month",
    "purchase_dow",
]

STATES = [
    "SP", "RJ", "MG", "RS", "PR", "SC", "BA", "GO", "PE", "CE",
    "DF", "ES", "PB", "RN", "MT", "MS", "PA", "MA", "AM", "RO",
]


def generate_data(n_rows: int = 20_000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    purchase_dates = pd.Timestamp("2017-01-01") + pd.to_timedelta(
        rng.integers(0, 730, n_rows), unit="D"
    )
    seller_states = rng.choice(STATES, n_rows)
    customer_states = rng.choice(STATES, n_rows)
    same_state = seller_states == customer_states
    distance = np.where(
        same_state,
        rng.gamma(2.2, 85, n_rows),
        rng.gamma(3.5, 260, n_rows),
    )
    distance = np.clip(distance, 5, 3_500)

    estimated_days = np.clip(
        np.round(6 + distance / 260 + rng.normal(0, 2.2, n_rows)),
        3,
        45,
    ).astype(int)
    weight = np.clip(rng.lognormal(np.log(1_800), 0.85, n_rows), 100, 30_000)
    freight = np.clip(8 + weight / 1_000 * 1.8 + distance / 150, 7, 90)
    price = np.clip(rng.lognormal(np.log(125), 0.9, n_rows), 10, 2_000)
    seller_late_rate = np.clip(rng.beta(2.2, 10, n_rows), 0.02, 0.55)

    logit = (
        -3.8
        + 0.0012 * distance
        + 7.0 * seller_late_rate
        + 0.12 * np.maximum(estimated_days - 10, 0)
        + 0.000030 * weight
        + 0.015 * freight
        + 0.15 * np.isin(purchase_dates.month, [11, 12])
        - 0.04 * np.isin(purchase_dates.month, [1, 2, 3])
        + rng.normal(0, 0.25, n_rows)
    )
    probability = 1 / (1 + np.exp(-logit))
    late = (rng.random(n_rows) < probability).astype(int)

    return pd.DataFrame({
        "order_id": [f"order-{i:07d}" for i in range(n_rows)],
        "purchase_date": purchase_dates,
        "distance_km": np.round(distance, 2),
        "seller_past_late_rate": np.round(seller_late_rate, 4),
        "estimated_days": estimated_days,
        "product_weight_g": np.round(weight, 1),
        "freight_value": np.round(freight, 2),
        "price": np.round(price, 2),
        "seller_state": seller_states,
        "customer_state": customer_states,
        "purchase_month": purchase_dates.month,
        "purchase_dow": purchase_dates.dayofweek,
        "late": late,
    })


def save_data(path: str | Path = "data/deliveries.csv", n_rows: int = 20_000) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    generate_data(n_rows=n_rows).to_csv(output, index=False)
    return output


if __name__ == "__main__":
    generated = save_data()
    print(f"Donnees generees: {generated}")