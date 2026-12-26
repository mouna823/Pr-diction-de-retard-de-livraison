"""Détecter la dérive : les livraisons reçues ressemblent-elles à celles de l'entraînement ?

python -m retard.drift       # code de sortie 1 s'il y a dérive
"""

import json
import sys

import pandas as pd

from retard.config import FEATURES, get_settings

LIMITE = 0.5  # écart des moyennes, en écarts-types de la référence
MINIMUM = 30  # en dessous, l'écart n'est que du hasard


def mean_shift(valeurs: pd.Series, reference: dict) -> float:
    return round(abs(float(valeurs.mean()) - reference["moyenne"]) / reference["ecart_type"], 3)


def main() -> int:
    settings = get_settings()
    reference = json.loads(settings.info_path.read_text(encoding="utf-8"))["reference"]
    if not settings.journal_path.exists():
        print("Aucune prédiction dans le journal.")
        return 0
    recues = pd.read_json(settings.journal_path, lines=True)
    if len(recues) < MINIMUM:
        print(f"{len(recues)} prédictions reçues : il en faut au moins {MINIMUM}.")
        return 0

    print(f"{len(recues)} prédictions comparées aux données d'entraînement")
    derive = False
    for variable in FEATURES:
        ecart = mean_shift(recues[variable], reference[variable])
        derive |= ecart > LIMITE
        print(f"  {variable:<20} {ecart:>6.3f}  {'DÉRIVE' if ecart > LIMITE else 'ok'}")
    return int(derive)


if __name__ == "__main__":
    sys.exit(main())
