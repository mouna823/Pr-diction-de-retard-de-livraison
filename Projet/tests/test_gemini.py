"""Les appels à Gemini, avec une fausse réponse de Google : rien ne sort du PC."""

import json

import httpx
import pytest

from retard import llm as ia
from retard.config import SCORE_MIN_GEMINI, get_settings
from retard.rag.answer import Reponse


@pytest.fixture
def google(monkeypatch):
    """Remplace l'envoi HTTP : garde la demande et renvoie la réponse choisie."""
    monkeypatch.setenv("GEMINI_API_KEY", "cle-gemini")
    boite = {"code": 200, "sortie": {}, "envois": 0, "coupures": 0}

    def faux_post(url, headers, json, timeout):
        boite.update(url=url, headers=headers, corps=json, envois=boite["envois"] + 1)
        if boite["coupures"] >= boite["envois"]:
            raise httpx.ConnectError("coupure")
        return httpx.Response(
            boite["code"], json=boite["sortie"], request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(ia.httpx, "post", faux_post)
    monkeypatch.setattr(ia.time, "sleep", lambda s: None)
    return boite


def test_llm_gemini(google):
    texte = json.dumps({"reponse": "Oui.", "sources": ["a.md"]})
    google["sortie"] = {"candidates": [{"content": {"parts": [{"text": texte}]}}]}
    schema = Reponse.model_json_schema()
    assert ia.llm("Q ?", schema) == texte
    assert google["corps"]["generationConfig"]["responseJsonSchema"] == schema
    assert google["headers"]["x-goog-api-key"] == "cle-gemini"
    assert "cle-gemini" not in google["url"]


def test_llm_gemini_reponse_bloquee(google):
    assert ia.llm("Q ?", {}) == ""  # la suite répond alors « Je ne trouve pas »


def test_embed_gemini_un_vecteur_par_texte(google):
    google["sortie"] = {"embeddings": [{"values": [1, 0]}, {"values": [0, 1]}]}
    assert ia.embed(["a", "b"]) == [[1, 0], [0, 1]]
    assert len(google["corps"]["requests"]) == 2


@pytest.mark.parametrize(
    ("code", "attendu"), [(429, "Limite gratuite"), (400, "GEMINI_API_KEY"), (503, "surchargé")]
)
def test_panne_gemini_expliquee(google, code, attendu):
    google["code"] = code
    with pytest.raises(httpx.HTTPStatusError) as err:
        ia.embed(["a"])
    message = ia.expliquer_panne(err.value)
    assert attendu in message and "cle-gemini" not in message


def test_coupure_reessayee(google):
    google["sortie"] = {"embeddings": [{"values": [1]}]}
    google["coupures"] = 2
    assert ia.embed(["a"]) == [[1]] and google["envois"] == 3


def test_coupure_durable(google):
    google["coupures"] = 9
    with pytest.raises(httpx.ConnectError) as err:
        ia.embed(["a"])
    assert "Internet" in ia.expliquer_panne(err.value) and google["envois"] == 3


def test_reglages_selon_le_fournisseur(google, monkeypatch):
    assert get_settings().index_path.name == "gemini"
    assert get_settings().score_min == SCORE_MIN_GEMINI
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert get_settings().index_path.name == "ollama"
