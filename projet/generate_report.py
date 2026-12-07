"""Generate a polished PDF version of the project report."""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


BASE_DIR = Path(__file__).resolve().parent
OUTPUT = BASE_DIR / "RAPPORT_PROJET.pdf"


def build_pdf() -> None:
    font_regular = Path("C:/Windows/Fonts/arial.ttf")
    font_bold = Path("C:/Windows/Fonts/arialbd.ttf")
    if font_regular.exists() and font_bold.exists():
        pdfmetrics.registerFont(TTFont("Arial", str(font_regular)))
        pdfmetrics.registerFont(TTFont("Arial-Bold", str(font_bold)))
        regular = "Arial"
        bold = "Arial-Bold"
    else:
        regular = "Helvetica"
        bold = "Helvetica-Bold"

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="CoverTitle",
        fontName=bold,
        fontSize=24,
        leading=29,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#173B5F"),
        spaceAfter=18,
    ))
    styles.add(ParagraphStyle(
        name="CoverSub",
        fontName=regular,
        fontSize=12,
        leading=17,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#4A6072"),
    ))
    styles.add(ParagraphStyle(
        name="HeadingPro",
        fontName=bold,
        fontSize=15,
        leading=20,
        textColor=colors.HexColor("#173B5F"),
        spaceBefore=12,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name="BodyPro",
        fontName=regular,
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#263746"),
        spaceAfter=7,
    ))

    def heading(text: str):
        return Paragraph(text, styles["HeadingPro"])

    def body(text: str):
        return Paragraph(text, styles["BodyPro"])

    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Rapport — Prédiction du retard de livraison",
        author="ESSIFI Aymene, LANOUARI Mouna, ZIDANI Rihab",
    )

    story = [
        Spacer(1, 3 * cm),
        Paragraph("PRÉDICTION DU RETARD<br/>DE LIVRAISON", styles["CoverTitle"]),
        Spacer(1, 1 * cm),
        Paragraph("Rapport de projet — Intelligence artificielle", styles["CoverSub"]),
        Spacer(1, 0.6 * cm),
        Paragraph("ESSIFI Aymene  •  LANOUARI Mouna  •  ZIDANI Rihab", styles["CoverSub"]),
        Spacer(1, 0.4 * cm),
        Paragraph("Version 1.0 — 7 décembre 2026", styles["CoverSub"]),
        PageBreak(),
        heading("1. Résumé exécutif"),
        body(
            "Ce projet propose une solution de classification supervisée permettant d'estimer "
            "la probabilité qu'une commande soit livrée après sa date promise. "
            "Une API FastAPI, un tableau de bord Streamlit, un pipeline reproductible et des "
            "tests automatisés constituent une application complète."
        ),
        heading("2. Objectif"),
        body(
            "Aider un responsable logistique à prioriser les commandes à risque afin de déclencher "
            "une relance vendeur, un suivi transporteur ou une communication proactive au client."
        ),
        heading("3. Méthodologie"),
        body(
            "Les données sont ordonnées chronologiquement : les 80 % premiers événements constituent "
            "l'ensemble d'entraînement et les 20 % derniers l'ensemble de test. La régression "
            "logistique utilise un prétraitement numérique et catégoriel, avec pondération des classes."
        ),
        heading("4. Résultats sur les données synthétiques"),
    ]

    table_data = [
        ["Indicateur", "Résultat"],
        ["Commandes d'entraînement", "16 017"],
        ["Commandes de test", "3 983"],
        ["Précision", "37,17 %"],
        ["Rappel", "92,09 %"],
        ["PR-AUC", "0,6008"],
        ["Seuil d'alerte", "25,71 %"],
    ]
    table = Table(table_data, colWidths=[9 * cm, 5 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173B5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), bold),
        ("FONTNAME", (0, 1), (-1, -1), regular),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5DF")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F9")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)

    story.extend([
        heading("5. Qualité et éthique"),
        body(
            "Le modèle n'utilise aucune date réelle de livraison, aucun avis client et aucun identifiant "
            "direct. Les décisions restent humaines : aucune pénalité vendeur ou remboursement "
            "automatique n'est effectué."
        ),
        heading("6. Limites"),
        body(
            "Les données synthétiques ne remplacent pas une validation sur les données Olist réelles. "
            "Une analyse par région et par période, ainsi qu'une surveillance continue, sont nécessaires "
            "avant toute utilisation professionnelle."
        ),
        heading("7. Conclusion"),
        body(
            "La solution fournit un socle complet et reproductible. Avec des données opérationnelles "
            "réelles, elle peut être améliorée par une comparaison de modèles, une validation temporelle "
            "plus fine et une gouvernance explicite des décisions."
        ),
        Spacer(1, 1 * cm),
        Paragraph(
            "Réalisé par ESSIFI Aymene — LANOUARI Mouna — ZIDANI Rihab",
            styles["CoverSub"],
        ),
    ])
    doc.build(story)


if __name__ == "__main__":
    build_pdf()
    print(f"Rapport PDF genere : {OUTPUT}")
