"""Streamlit dashboard for delivery delay predictions."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from data_generator import FEATURE_COLUMNS
from model import load_model


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "delivery_model.joblib"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"
DATA_PATH = BASE_DIR / "data" / "deliveries.csv"

st.set_page_config(page_title="Prediction de retard", page_icon=":truck:", layout="wide")
st.markdown(
    """
    <style>
    .block-container { max-width: 1280px; padding-top: 1.5rem; }
    [data-testid="stMetric"] {
        background: #f7f9fc;
        border: 1px solid #e6ebf2;
        border-radius: 10px;
        padding: 14px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.title("Prediction du risque de retard de livraison")
st.caption("Outil d'aide a la decision - aucune sanction automatique")

if not MODEL_PATH.exists() or not METRICS_PATH.exists():
    st.error("Modele absent. Lancez `py train.py` depuis le dossier `projet`.")
    st.stop()

model = load_model(MODEL_PATH)
metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
states = [
    "SP", "RJ", "MG", "RS", "PR", "SC", "BA", "GO", "PE", "CE",
    "DF", "ES", "PB", "RN", "MT", "MS", "PA", "MA", "AM", "RO",
]

tab_predict, tab_data, tab_quality = st.tabs(["Nouvelle prediction", "Donnees", "Qualite"])

with tab_predict:
    left, right = st.columns([1.15, 0.85])
    with left:
        st.subheader("Caracteristiques disponibles avant livraison")
        col1, col2, col3 = st.columns(3)
        with col1:
            distance = st.number_input("Distance vendeur-client (km)", 5.0, 3500.0, 450.0)
            seller_rate = st.slider("Taux historique de retard vendeur", 0.0, 1.0, 0.12)
            estimated_days = st.slider("Delai estime (jours)", 1, 90, 12)
        with col2:
            weight = st.number_input("Poids du produit (g)", 100.0, 30000.0, 1800.0)
            freight = st.number_input("Frais de port", 0.0, 500.0, 25.0)
            price = st.number_input("Prix produit", 0.0, 5000.0, 120.0)
        with col3:
            seller_state = st.selectbox("Etat vendeur", states, index=0)
            customer_state = st.selectbox("Etat client", states, index=1)
            month = st.slider("Mois d'achat", 1, 12, 6)
            dow = st.selectbox(
                "Jour de semaine",
                list(range(7)),
                format_func=lambda x: ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"][x],
            )

        if st.button("Evaluer le risque", type="primary", use_container_width=True):
            row = pd.DataFrame([{
                "distance_km": distance,
                "seller_past_late_rate": seller_rate,
                "estimated_days": estimated_days,
                "product_weight_g": weight,
                "freight_value": freight,
                "price": price,
                "seller_state": seller_state,
                "customer_state": customer_state,
                "purchase_month": month,
                "purchase_dow": dow,
            }])
            st.session_state["probability"] = float(model.predict_proba(row)[0, 1])
            st.session_state["threshold"] = float(metrics["threshold"])

    with right:
        st.subheader("Decision")
        if "probability" not in st.session_state:
            st.info("Renseignez une commande puis lancez l'evaluation.")
        else:
            probability = st.session_state["probability"]
            threshold = st.session_state["threshold"]
            st.metric("Probabilite de retard", f"{probability:.1%}")
            if probability >= threshold:
                st.warning("Alerte : risque eleve - recommander une relance ou un suivi")
            elif probability >= threshold * 0.7:
                st.info("Risque modere - surveillance recommandee")
            else:
                st.success("Aucun risque eleve selon le seuil actuel")
            st.progress(min(max(probability, 0.0), 1.0), text=f"Seuil d'alerte: {threshold:.1%}")

with tab_data:
    st.subheader("Distribution des commandes")
    if DATA_PATH.exists():
        data = pd.read_csv(DATA_PATH)
        col1, col2, col3 = st.columns(3)
        col1.metric("Commandes", f"{len(data):,}")
        col2.metric("Taux de retard", f"{data['late'].mean():.1%}")
        col3.metric("Distance moyenne", f"{data['distance_km'].mean():.0f} km")
        fig = px.histogram(data, x="distance_km", color="late", barmode="overlay", nbins=40)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Executez `py data_generator.py` pour creer les donnees.")

with tab_quality:
    st.subheader("Metriques hors echantillon")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Precision", f"{metrics['precision']:.1%}")
    col2.metric("Rappel", f"{metrics['recall']:.1%}")
    col3.metric("PR-AUC", f"{metrics['average_precision']:.3f}")
    col4.metric("Seuil", f"{metrics['threshold']:.1%}")
    st.json(metrics)
