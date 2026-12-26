"""Interface, fichiers Docker, CI, fiche du modèle : ce qui est livré est cohérent."""

import re

import mlflow
import pytest
import yaml
from streamlit.testing.v1 import AppTest

from retard import __version__
from retard.config import ROOT, get_settings


def lire(nom: str) -> str:
    return (ROOT / nom).read_text(encoding="utf-8")


def test_interface_prediction(env, monkeypatch):
    explication = {"contributions": {"distance_km": 1.0, "marge_relative": -0.5}}
    monkeypatch.setattr(
        "retard.client.RetardClient.predict",
        lambda self, x: {"probabilite_retard": 0.62, "alerte": True, "seuil": 0.23},
    )
    monkeypatch.setattr("retard.client.RetardClient.explain", lambda self, x: explication)
    page = AppTest.from_file(str(ROOT / "ui" / "app.py"), default_timeout=60).run()
    assert not page.exception
    assert page.metric[0].value == "3 000"
    page.button[0].click().run()
    assert "ALERTE : 62 %" in page.error[0].value


def test_interface_api_arretee(env):
    page = AppTest.from_file(str(ROOT / "ui" / "app.py"), default_timeout=60).run()
    page.sidebar.text_input[0].set_value("http://localhost:9").run()
    page.button[0].click().run()
    assert "injoignable" in page.error[0].value


def test_l_image_ne_contient_ni_secret_ni_donnees():
    ignores = lire(".dockerignore").split()
    assert {".env", "data/", "models/", "mlflow.db", ".git/"} <= set(ignores)
    dockerfile = lire("Dockerfile")
    assert dockerfile.index("RUN pip install") < dockerfile.index("COPY retard/")
    assert "0.0.0.0" in dockerfile and "USER app" in dockerfile


def test_compose():
    services = yaml.safe_load(lire("compose.yaml"))["services"]
    assert services["ui"]["environment"]["RETARD_API_URL"] == "http://api:8000"
    assert "./models:/app/models:ro" in services["api"]["volumes"]
    assert services["api"]["image"].endswith(__version__)


def test_ci_teste_avant_de_publier():
    jobs = yaml.safe_load(lire(".github/workflows/ci.yml"))["jobs"]
    commandes = " ".join(s.get("run", "") for s in jobs["test"]["steps"])
    assert "ruff check" in commandes and "pytest" in commandes
    assert jobs["image"]["needs"] == "test"


def test_env_ignore_par_git():
    assert ".env" in lire(".gitignore").split()
    assert "changez-moi" in lire(".env.example")


def test_la_fiche_donne_le_seuil_et_la_version_du_code(monkeypatch):
    monkeypatch.delenv("RETARD_SEUIL", raising=False)
    fiche = lire("docs/model_card.md")
    seuil = re.search(r"Seuil utilisé : (\d,\d+)", fiche).group(1).replace(",", ".")
    assert float(seuil) == get_settings().threshold
    assert f"Version : {__version__}" in fiche


@pytest.mark.filterwarnings("ignore")
def test_un_run_mlflow_garde_la_version_des_donnees(tmp_path):
    from retard.tracking import file_md5, log_run

    (tmp_path / "d.csv").write_text("abc", encoding="utf-8")
    uri = f"sqlite:///{tmp_path / 'm.db'}"
    run_id = log_run("essai", {"data_md5": file_md5(tmp_path / "d.csv")}, {"cout": 1}, uri=uri)
    assert mlflow.get_run(run_id).data.params["data_md5"] == "900150983cd24fb0d6963f7d28e17f72"
