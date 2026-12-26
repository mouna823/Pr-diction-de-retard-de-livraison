"""L'interface : python -m streamlit run ui/app.py"""

import os

import httpx
import pandas as pd
import streamlit as st

from retard.client import APIError, RetardClient
from retard.config import FEATURES, TARGET, get_settings
from retard.data import load_data

NOMS = {
    "distance_km": "Distance (km)",
    "meme_etat": "Même État",
    "poids_kg": "Poids (kg)",
    "volume_l": "Volume (litres)",
    "prix": "Prix",
    "frais_port": "Frais de port",
    "nb_articles": "Nombre d'articles",
    "delai_preparation_j": "Préparation (jours)",
    "marge_relative": "Marge relative",
}

st.set_page_config(page_title="Retard de livraison", layout="wide")
st.title("Prédiction de retard de livraison")
with st.sidebar:
    st.header("Connexion")
    url = st.text_input("Adresse de l'API", os.getenv("RETARD_API_URL", "http://localhost:8000"))
    cle = st.text_input("Clé API", type="password")
    st.caption("La clé se trouve dans le fichier .env du serveur.")
client = RetardClient(url, cle)


@st.cache_data
def charger() -> pd.DataFrame:
    return load_data(get_settings().data_path)


def appeler(fonction, *args):
    """Appelle l'API et affiche l'erreur, s'il y en a une."""
    try:
        return fonction(*args)
    except APIError as err:
        st.error(f"Erreur {err.code} : {err.detail}")
    except httpx.HTTPError:
        st.error("API injoignable : vérifiez son adresse, et qu'elle est démarrée.")
    return None


onglet_prediction, onglet_donnees, onglet_assistant = st.tabs(
    ["Prédiction", "Données", "Assistant"]
)

with onglet_prediction:
    st.write("Décrivez un colis au moment de sa remise au transporteur.")
    with st.form("livraison"):
        c1, c2, c3 = st.columns(3)
        livraison = {
            "distance_km": c1.number_input("Distance (km)", 0.0, 6000.0, 2300.0, 50.0),
            "delai_preparation_j": c1.number_input("Jours de préparation", 0.0, 60.0, 6.0, 1.0),
            "jours_restants": c1.number_input("Jours avant la date promise", 0.0, 90.0, 7.0, 1.0),
            "poids_kg": c2.number_input("Poids (kg)", 0.0, 200.0, 1.5, 0.5),
            "volume_l": c2.number_input("Volume (litres)", 0.0, 2000.0, 12.0, 1.0),
            "nb_articles": c2.number_input("Nombre d'articles", 1, 50, 1),
            "prix": c3.number_input("Prix des articles", 0.0, 20000.0, 120.0, 10.0),
            "frais_port": c3.number_input("Frais de port", 0.0, 3000.0, 35.0, 1.0),
            "transport_recent_j": c3.number_input(
                "Durée récente du transport (jours)",
                1.0,
                60.0,
                6.0,
                0.5,
                help="Moyenne des 30 derniers jours, tous colis confondus",
            ),
            "meme_etat": st.checkbox("Vendeur et client dans le même État"),
        }
        envoye = st.form_submit_button("Prédire", type="primary")
    if envoye and (resultat := appeler(client.predict, livraison)):
        proba = round(resultat["probabilite_retard"] * 100)
        if resultat["alerte"]:
            st.error(f"ALERTE : {proba} % de risque de retard (seuil {resultat['seuil']:.0%})")
        else:
            st.success(
                f"Pas d'alerte : {proba} % de risque de retard (seuil {resultat['seuil']:.0%})"
            )
        if explication := appeler(client.explain, livraison):
            st.subheader("Pourquoi ?")
            st.caption(
                "À droite de zéro, la variable augmente le risque ; à gauche, elle le réduit."
            )
            parts = pd.Series(explication["contributions"]).rename(index=NOMS)
            st.bar_chart(parts, horizontal=True, y_label="Effet sur le risque (logit)", sort=False)
        st.info("L'alerte est une aide : l'agent d'expédition garde la décision.")

with onglet_donnees:
    if not get_settings().data_path.exists():
        st.warning("Données absentes : lancez python -m retard.dataset")
    else:
        df = charger()
        c1, c2, c3 = st.columns(3)
        c1.metric("Livraisons", f"{len(df):,}".replace(",", " "))
        c2.metric("Taux de retard", f"{df[TARGET].mean():.1%}")
        c3.metric("Distance moyenne", f"{df['distance_km'].mean():.0f} km")
        st.subheader("Taux de retard par mois")
        mois = df["date_remise"].dt.strftime("%Y-%m")
        st.bar_chart((df.groupby(mois)[TARGET].mean() * 100).round(1), y_label="% en retard")
        variable = st.selectbox(
            "Taux de retard selon", FEATURES, index=len(FEATURES) - 1, format_func=NOMS.get
        )
        if variable == "marge_relative":
            st.caption("Jours restants divisés par la durée récente du transport : 2 = deux fois.")
        tranches = pd.qcut(df[variable], 10, duplicates="drop")
        taux = df.groupby(tranches, observed=True)[TARGET].mean() * 100
        taux.index = [round(i.mid, 2) for i in taux.index]
        st.bar_chart(taux.round(1), x_label=NOMS[variable], y_label="% en retard")

with onglet_assistant:
    st.write("Posez une question sur les procédures logistiques. La réponse cite ses documents.")
    with st.form("question"):
        texte = st.text_input(
            "Question", "Le système signale un risque de retard, que dois-je faire ?"
        )
        demande = st.form_submit_button("Demander", type="primary")
    if demande:
        with st.spinner("Recherche dans les procédures..."):
            reponse = appeler(client.question, texte)
        if reponse:
            st.markdown(f"**Réponse.** {reponse['reponse']}")
            st.caption("Sources : " + (", ".join(reponse["sources"]) or "aucune"))
            st.info("Une réponse citée peut être fausse : vérifiez le document avant d'agir.")
