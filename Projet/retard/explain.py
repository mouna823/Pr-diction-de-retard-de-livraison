"""Expliquer : quelles variables comptent, et pourquoi telle alerte.

Pour une régression logistique, sur l'échelle du logit, base + contributions = prédiction.
C'est exact : ni bibliothèque, ni approximation.

python -m retard.explain
"""

import math

import pandas as pd

from retard.config import FEATURES, get_settings
from retard.predict import Predictor


def importance_globale(model) -> dict[str, float]:
    """Effet d'un écart-type de chaque variable sur le logit, du plus fort au plus faible."""
    coefs = zip(FEATURES, model.named_steps["clf"].coef_[0], strict=True)
    return {v: round(float(c), 3) for v, c in sorted(coefs, key=lambda vc: -abs(vc[1]))}


def contributions(model, livraison: dict) -> dict:
    standard = model.named_steps["scale"].transform(pd.DataFrame([livraison])[FEATURES])[0]
    clf = model.named_steps["clf"]
    parts = {v: float(c * x) for v, c, x in zip(FEATURES, clf.coef_[0], standard, strict=True)}
    base = float(clf.intercept_[0])
    logit = base + sum(parts.values())
    return {
        "base": round(base, 4),
        "contributions": {
            v: round(p, 4) for v, p in sorted(parts.items(), key=lambda vp: -abs(vp[1]))
        },
        "logit": round(logit, 4),
        "probabilite_retard": round(1 / (1 + math.exp(-logit)), 4),
    }


def main() -> None:
    model = Predictor.load(get_settings()).model
    print("Effet d'un écart-type de chaque variable sur le logit :")
    for variable, coef in importance_globale(model).items():
        print(f"  {variable:<20} {coef:+.3f}")


if __name__ == "__main__":
    main()
