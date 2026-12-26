"""Mesurer un modèle, et choisir le seuil d'alerte d'après le coût des erreurs.

python -m retard.evaluation
"""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from retard.config import COUT_FAUSSE_ALERTE, COUT_RETARD_RATE, FEATURES, TARGET, get_settings

SEUILS = [round(s, 2) for s in np.arange(0.02, 0.96, 0.01)]


def matrice_confusion(y, proba, seuil: float) -> dict[str, int]:
    """Une alerte est donnée quand la probabilité atteint le seuil."""
    y, alerte = np.asarray(y) == 1, np.asarray(proba) >= seuil
    return {
        "vp": int((alerte & y).sum()),
        "fp": int((alerte & ~y).sum()),
        "fn": int((~alerte & y).sum()),
        "vn": int((~alerte & ~y).sum()),
    }


def cout(m: dict[str, int]) -> int:
    return m["fn"] * COUT_RETARD_RATE + m["fp"] * COUT_FAUSSE_ALERTE


def metriques(y, proba, seuil: float) -> dict[str, float]:
    m = matrice_confusion(y, proba, seuil)
    alertes, retards = m["vp"] + m["fp"], m["vp"] + m["fn"]
    precision = m["vp"] / alertes if alertes else 0.0
    rappel = m["vp"] / retards if retards else 0.0
    f1 = 2 * precision * rappel / (precision + rappel) if precision + rappel else 0.0
    return {
        "seuil": seuil,
        "exactitude": round((m["vp"] + m["vn"]) / len(y), 3),
        "precision": round(precision, 3),
        "rappel": round(rappel, 3),
        "f1": round(f1, 3),
        "auc": round(float(roc_auc_score(y, proba)), 3),
        "ap": round(float(average_precision_score(y, proba)), 3),
        "alertes": alertes,
        "cout": cout(m),
    }


def meilleur_seuil(y, proba) -> float:
    """Le seuil le moins cher ; à coût égal, le plus haut (moins d'alertes)."""
    return min(SEUILS, key=lambda s: (cout(matrice_confusion(y, proba, s)), -s))


def seuil_theorique() -> float:
    """Alerter vaut la peine quand p x coût du retard > (1 - p) x coût de la fausse alerte."""
    return COUT_FAUSSE_ALERTE / (COUT_FAUSSE_ALERTE + COUT_RETARD_RATE)


def main() -> None:
    from retard.data import load_data, split
    from retard.predict import Predictor

    settings = get_settings()
    _, validation, _ = split(load_data(settings.data_path))
    model = Predictor.load(settings).model
    proba = model.predict_proba(validation[FEATURES])[:, 1]
    y = validation[TARGET]

    print(f"Validation : {len(y)} livraisons, {int(y.sum())} retards")
    print(
        f"{'seuil':>6} {'alertes':>8} {'rappel':>7} {'précision':>10} {'F1':>6} {'coût (DH)':>10}"
    )
    for s in [0.05, 0.10, 0.14, 0.20, 0.23, 0.30, 0.40, 0.50]:
        m = metriques(y, proba, s)
        print(
            f"{s:>6.2f} {m['alertes']:>8} {m['rappel']:>7.3f} {m['precision']:>10.3f}"
            f" {m['f1']:>6.3f} {m['cout']:>10}"
        )
    f1_max = max(SEUILS, key=lambda s: metriques(y, proba, s)["f1"])
    print(f"Seuil le moins cher : {meilleur_seuil(y, proba):.2f}")
    print(f"Seuil théorique     : {seuil_theorique():.3f}")
    print(f"Seuil du meilleur F1 : {f1_max:.2f}")


if __name__ == "__main__":
    main()
