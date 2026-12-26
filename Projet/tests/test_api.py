import json

import pytest

AGENT = {"X-API-Key": "cle-agent"}
ADMIN = {"X-API-Key": "cle-admin"}


def test_health_est_public(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["model_loaded"] is True


def test_prediction(client, livraison):
    r = client.post("/v1/predict", json=livraison, headers=AGENT)
    assert r.status_code == 200
    corps = r.json()
    assert 0 <= corps["probabilite_retard"] <= 1
    assert corps["alerte"] == (corps["probabilite_retard"] >= corps["seuil"])


@pytest.mark.parametrize("entetes", [{}, {"X-API-Key": "fausse"}, {"X-API-Key": ""}])
def test_sans_bonne_cle_401(client, livraison, entetes):
    assert client.post("/v1/predict", json=livraison, headers=entetes).status_code == 401


@pytest.mark.parametrize(
    "description, changement",
    [
        ("distance absurde", {"distance_km": 50000}),
        ("jours négatifs", {"jours_restants": -3}),
        ("texte au lieu d'un nombre", {"poids_kg": "lourd"}),
        ("champ en trop", {"client": "Dupont"}),
        ("aucun article", {"nb_articles": 0}),
    ],
)
def test_requete_refusee_422(client, livraison, description, changement):
    r = client.post("/v1/predict", json={**livraison, **changement}, headers=AGENT)
    assert r.status_code == 422, description


def test_champ_manquant_422(client, livraison):
    del livraison["distance_km"]
    assert client.post("/v1/predict", json=livraison, headers=AGENT).status_code == 422


def test_mauvaise_route_404(client):
    assert client.post("/v1/predcit", json={}, headers=AGENT).status_code == 404


def test_modele_absent_503(env, livraison, monkeypatch):
    from fastapi.testclient import TestClient

    from retard.api.main import app

    monkeypatch.setenv("RETARD_MODELS_DIR", str(env / "vide"))
    with TestClient(app) as c:
        assert c.get("/health").json()["model_loaded"] is False
        assert c.post("/v1/predict", json=livraison, headers=AGENT).status_code == 503


def test_explication_coherente_avec_la_prediction(client, livraison):
    p = client.post("/v1/predict", json=livraison, headers=AGENT).json()
    e = client.post("/v1/explain", json=livraison, headers=AGENT).json()
    assert e["probabilite_retard"] == p["probabilite_retard"]


def test_journal_sans_cle_ni_identifiant(client, env, livraison):
    client.post("/v1/predict", json=livraison, headers=AGENT)
    texte = (env / "logs" / "predictions.jsonl").read_text(encoding="utf-8")
    assert "cle-agent" not in texte
    assert json.loads(texte)["marge_relative"] == pytest.approx(15 / 8)


def test_cors(client):
    demande = {"Access-Control-Request-Method": "POST"}
    ok = client.options("/v1/predict", headers={"Origin": "http://localhost:5500", **demande})
    non = client.options("/v1/predict", headers={"Origin": "http://pirate.example", **demande})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5500"
    assert "access-control-allow-origin" not in non.headers


def test_question_sans_index_503(client):
    r = client.post("/v1/question", json={"question": "Que faire ?"}, headers=AGENT)
    assert r.status_code == 503


def test_question_trop_longue_422(client):
    r = client.post("/v1/question", json={"question": "x" * 501}, headers=AGENT)
    assert r.status_code == 422


def test_reindex_reserve_a_l_admin(client, monkeypatch):
    from conftest import faux_embed

    monkeypatch.setattr("retard.api.main.embed", faux_embed)
    assert client.post("/v1/reindex", headers=AGENT).status_code == 403
    r = client.post("/v1/reindex", headers=ADMIN)
    assert r.status_code == 200 and r.json()["phrases_retirees"] == 1
