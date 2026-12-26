"""Fabrique data/livraisons.csv à partir des tables brutes d'Olist (jeu public, licence MIT).

python -m retard.dataset                      # toutes les commandes
python -m retard.dataset --jusqu-au 2018-01-01   # seulement le passé (version 1 des données)
"""

import argparse
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

from retard.config import FEATURES, FEATURES_V1, JOURS_RECENTS, TARGET, TIME_COLUMN, get_settings

SOURCE = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/"
TABLES = ["orders", "order_items", "products", "sellers", "customers", "geolocation"]


def telecharger(dossier: Path) -> None:
    """Télécharge les tables manquantes (environ 110 Mo en tout)."""
    dossier.mkdir(parents=True, exist_ok=True)
    for table in TABLES:
        nom = f"olist_{table}_dataset.csv"
        if (dossier / nom).exists():
            continue
        print(f"Téléchargement de {nom}...")
        reponse = httpx.get(SOURCE + nom, timeout=300, follow_redirects=True)
        reponse.raise_for_status()
        (dossier / nom).write_bytes(reponse.content)


def distance_km(lat1, lon1, lat2, lon2):
    """Distance à vol d'oiseau entre deux points (formule de haversine)."""
    lat1, lon1, lat2, lon2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def positions(geo: pd.DataFrame) -> pd.DataFrame:
    """Une position (médiane) par code postal, en écartant les points hors du Brésil."""
    geo = geo.set_axis(["code_postal", "lat", "lon", "ville", "etat"], axis=1)
    geo = geo[geo["lat"].between(-34, 6) & geo["lon"].between(-74, -34)]
    return geo.groupby("code_postal")[["lat", "lon"]].median()


def transport_recent(remise: pd.Series, livraison: pd.Series) -> np.ndarray:
    """Durée moyenne du transport des colis livrés dans les 30 jours AVANT chaque remise.

    Le jour même est exclu : le matin, on ne connaît que les livraisons de la veille.
    """
    duree = (livraison - remise).dt.days
    par_jour = duree.groupby(livraison).agg(["sum", "size"])
    par_jour = par_jour.reindex(pd.date_range(remise.min(), livraison.max()), fill_value=0)
    fenetre = par_jour.rolling(JOURS_RECENTS, min_periods=1).sum().shift(1)
    moyenne = fenetre["sum"] / fenetre["size"].replace(0, np.nan)
    return remise.map(moyenne).to_numpy()


def make_dataset(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Une ligne par commande livrée, avec ce que l'on sait à la remise au transporteur."""
    # 1. Les articles, additionnés par commande
    articles = tables["order_items"].merge(tables["products"], on="product_id")
    articles["volume_l"] = (
        articles["product_length_cm"] * articles["product_height_cm"] * articles["product_width_cm"]
    ) / 1000
    colis = articles.groupby("order_id").agg(
        nb_articles=("price", "size"),
        prix=("price", "sum"),
        frais_port=("freight_value", "sum"),
        poids_kg=("product_weight_g", lambda g: g.sum() / 1000),
        volume_l=("volume_l", "sum"),
        nb_vendeurs=("seller_id", "nunique"),
        seller_id=("seller_id", "first"),
    )
    colis = colis[colis["nb_vendeurs"] == 1]  # un seul vendeur : une seule distance

    # 2. Commande + colis + vendeur + client
    commandes = tables["orders"]
    commandes = commandes[commandes["order_status"] == "delivered"].dropna(
        subset=["order_delivered_carrier_date", "order_delivered_customer_date"]
    )
    df = (
        commandes.merge(colis, on="order_id")
        .merge(tables["sellers"], on="seller_id")
        .merge(tables["customers"], on="customer_id")
    )
    achat, remise, livraison, promise = (
        pd.to_datetime(df[c])
        for c in (
            "order_purchase_timestamp",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        )
    )

    # 3. Les variables, toutes connues au moment de la remise
    ou = positions(tables["geolocation"])
    vendeur = ou.reindex(df["seller_zip_code_prefix"].astype(str).str.zfill(5)).to_numpy()
    client = ou.reindex(df["customer_zip_code_prefix"].astype(str).str.zfill(5)).to_numpy()
    df["distance_km"] = distance_km(vendeur[:, 0], vendeur[:, 1], client[:, 0], client[:, 1])
    df["meme_etat"] = (df["seller_state"] == df["customer_state"]).astype(int)
    df["delai_preparation_j"] = (remise - achat).dt.total_seconds() / 86400
    df["jours_restants"] = (promise - remise.dt.normalize()).dt.days
    df["transport_recent_j"] = transport_recent(
        remise.dt.normalize(), livraison.dt.normalize()
    ).round(2)
    df["marge_relative"] = df["jours_restants"] / df["transport_recent_j"].clip(lower=1)
    df[TIME_COLUMN] = remise.dt.normalize()

    # 4. La cible : livré après le jour promis
    df[TARGET] = (livraison.dt.normalize() > promise).astype(int)

    # 5. Lignes incohérentes, et colis déjà en retard à la remise (une règle suffit pour eux)
    df = df.dropna(subset=FEATURES)
    df = df[df["delai_preparation_j"].between(0, 60) & df["jours_restants"].between(0, 90)]

    # Aucun identifiant, ville ni code postal dans le fichier final
    df = df.rename(columns={"seller_state": "etat_vendeur", "customer_state": "etat_client"})
    nombres = [*FEATURES_V1, "transport_recent_j", "marge_relative"]
    df[nombres] = df[nombres].round(3)
    colonnes = [TIME_COLUMN, "etat_vendeur", "etat_client", *nombres, TARGET]
    return df[colonnes].sort_values(TIME_COLUMN, kind="stable").reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jusqu-au", help="ne garder que les remises avant cette date")
    args = parser.parse_args()

    settings = get_settings()
    brut = settings.data_dir / "brut"
    telecharger(brut)
    types = {
        "seller_zip_code_prefix": str,
        "customer_zip_code_prefix": str,
        "geolocation_zip_code_prefix": str,
    }
    tables = {t: pd.read_csv(brut / f"olist_{t}_dataset.csv", dtype=types) for t in TABLES}
    df = make_dataset(tables)
    if args.jusqu_au:
        df = df[df[TIME_COLUMN] < args.jusqu_au]
    df.to_csv(settings.data_path, index=False, date_format="%Y-%m-%d", lineterminator="\n")
    print(f"{settings.data_path} : {len(df)} livraisons, {df[TARGET].mean():.1%} en retard")


if __name__ == "__main__":
    main()
