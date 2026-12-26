import numpy as np
import pandas as pd
import pytest

from retard.config import DEBUT_TEST, DEBUT_VALIDATION, FEATURES, TARGET
from retard.data import load_data, split
from retard.dataset import distance_km, make_dataset, transport_recent


def tables() -> dict[str, pd.DataFrame]:
    """Trois commandes : une à l'heure, une en retard, une annulée."""
    return {
        "orders": pd.DataFrame(
            {
                "order_id": ["a", "b", "c"],
                "customer_id": ["k1", "k2", "k3"],
                "order_status": ["delivered", "delivered", "canceled"],
                "order_purchase_timestamp": ["2018-01-01 10:00", "2018-01-10 10:00", "2018-01-11"],
                "order_delivered_carrier_date": ["2018-01-03 10:00", "2018-01-12 10:00", None],
                "order_delivered_customer_date": ["2018-01-06 12:00", "2018-01-20 12:00", None],
                "order_estimated_delivery_date": ["2018-01-15", "2018-01-18", "2018-01-30"],
            }
        ),
        "order_items": pd.DataFrame(
            {
                "order_id": ["a", "a", "b"],
                "product_id": ["p", "p", "p"],
                "seller_id": ["s", "s", "s"],
                "price": [10.0, 10.0, 50.0],
                "freight_value": [5.0, 5.0, 9.0],
            }
        ),
        "products": pd.DataFrame(
            {
                "product_id": ["p"],
                "product_weight_g": [500],
                "product_length_cm": [10],
                "product_height_cm": [10],
                "product_width_cm": [10],
            }
        ),
        "sellers": pd.DataFrame(
            {"seller_id": ["s"], "seller_zip_code_prefix": ["01000"], "seller_state": ["SP"]}
        ),
        "customers": pd.DataFrame(
            {
                "customer_id": ["k1", "k2", "k3"],
                "customer_zip_code_prefix": ["01000", "20000", "20000"],
                "customer_state": ["SP", "RJ", "RJ"],
            }
        ),
        "geolocation": pd.DataFrame(
            {
                "z": ["01000", "20000"],
                "lat": [-23.55, -22.9],
                "lon": [-46.63, -43.2],
                "v": ["sp", "rj"],
                "e": ["SP", "RJ"],
            }
        ),
    }


def test_distance_sao_paulo_rio():
    assert distance_km(-23.55, -46.63, -22.9, -43.2) == pytest.approx(357, abs=10)


def test_le_jeu_de_donnees_est_construit_correctement():
    df = make_dataset(tables())
    # « a » n'a aucun historique de transport : seule « b » reste ; « c » est annulée
    assert len(df) == 1
    b = df.iloc[0]
    assert b[TARGET] == 1
    assert b["jours_restants"] == 6
    assert b["transport_recent_j"] == 3
    assert b["marge_relative"] == 2
    assert b["meme_etat"] == 0


def test_aucune_donnee_personnelle():
    interdits = ("customer", "seller", "zip", "city", "order_id")
    assert not [c for c in make_dataset(tables()).columns if any(i in c for i in interdits)]


def test_la_duree_recente_ne_regarde_pas_le_futur():
    remise = pd.to_datetime(pd.Series(["2018-01-01", "2018-01-05", "2018-01-06"]))
    livraison = pd.to_datetime(pd.Series(["2018-01-05", "2018-01-25", "2018-01-30"]))
    durees = transport_recent(remise, livraison)
    # Le colis livré le 5 n'est connu qu'à partir du 6
    assert np.isnan(durees[0]) and np.isnan(durees[1])
    assert durees[2] == 4


def test_le_decoupage_respecte_le_temps(dossier):
    train, validation, test = split(load_data(dossier / "data" / "livraisons.csv"))
    assert train["date_remise"].max() < pd.Timestamp(DEBUT_VALIDATION)
    assert validation["date_remise"].max() < pd.Timestamp(DEBUT_TEST)
    assert test["date_remise"].min() >= pd.Timestamp(DEBUT_TEST)


def test_colonne_manquante_refusee(tmp_path):
    pd.DataFrame({"date_remise": ["2018-01-01"], FEATURES[0]: [1]}).to_csv(tmp_path / "x.csv")
    with pytest.raises(ValueError, match="Colonnes absentes"):
        load_data(tmp_path / "x.csv")
