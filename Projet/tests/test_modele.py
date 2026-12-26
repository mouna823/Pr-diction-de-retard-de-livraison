"""Évaluation, comportement du modèle, explication, dérive."""

import json

import pandas as pd
import pytest

from retard import drift
from retard.config import FEATURES, get_settings
from retard.evaluation import cout, matrice_confusion, meilleur_seuil, metriques, seuil_theorique
from retard.explain import contributions
from retard.predict import Predictor

Y = [1, 1, 0, 0]
P = [0.9, 0.3, 0.6, 0.1]


def test_matrice_et_cout():
    m = matrice_confusion(Y, P, 0.5)
    assert m == {"vp": 1, "fp": 1, "fn": 1, "vn": 1}
    assert cout(m) == 70


def test_metriques_sans_alerte():
    m = metriques(Y, P, 0.95)
    assert m["rappel"] == 0 and m["precision"] == 0 and m["cout"] == 120


def test_meilleur_seuil():
    assert meilleur_seuil(Y, P) == 0.3
    assert seuil_theorique() == pytest.approx(1 / 7)


def test_le_modele_bat_les_references(env):
    info = json.loads(get_settings().info_path.read_text(encoding="utf-8"))
    couts = {nom: m["cout"] for nom, m in info["validation"].items()}
    assert couts[info["modele"]] < couts["jamais_de_retard"]
    assert couts[info["modele"]] < couts["regle_km_par_jour"]


@pytest.mark.parametrize(
    "variable, valeur",
    [("distance_km", 2500), ("delai_preparation_j", 9), ("jours_restants", 3)],
)
def test_le_risque_monte_dans_le_bon_sens(env, livraison, variable, valeur):
    p = Predictor.load(get_settings())
    avant = p.predict(livraison)["probabilite_retard"]
    assert p.predict({**livraison, variable: valeur})["probabilite_retard"] > avant


def test_l_ordre_des_champs_ne_change_rien(env, livraison):
    p = Predictor.load(get_settings())
    assert p.predict(dict(reversed(list(livraison.items())))) == p.predict(livraison)


def test_cas_extreme_donne_une_alerte(env, livraison):
    cas = {**livraison, "distance_km": 3000, "delai_preparation_j": 10, "jours_restants": 0}
    assert Predictor.load(get_settings()).predict(cas)["alerte"]


def test_duree_recente_absente_utilise_la_derniere_connue(env, livraison):
    p = Predictor.load(get_settings())
    sans = p.preparer({**livraison, "transport_recent_j": None})
    assert sans["marge_relative"] == pytest.approx(15 / max(p.info["transport_recent_j"], 1))


def test_base_plus_contributions_redonne_la_prediction(env, livraison):
    p = Predictor.load(get_settings())
    if p.info["modele"] != "regression_logistique":
        pytest.skip("explication exacte réservée à la régression logistique")
    e = contributions(p.model, p.preparer(livraison))
    assert e["base"] + sum(e["contributions"].values()) == pytest.approx(e["logit"], abs=0.001)
    assert e["probabilite_retard"] == p.predict(livraison)["probabilite_retard"]


def journal(decalage: float) -> None:
    s = get_settings()
    reference = json.loads(s.info_path.read_text(encoding="utf-8"))["reference"]
    ligne = {v: reference[v]["moyenne"] for v in FEATURES}
    ligne["delai_preparation_j"] += decalage
    s.logs_dir.mkdir(parents=True)
    pd.DataFrame([ligne] * 40).to_json(s.journal_path, orient="records", lines=True)


@pytest.mark.parametrize("decalage, code", [(0, 0), (30, 1)])
def test_derive(env, decalage, code):
    journal(decalage)
    assert drift.main() == code
