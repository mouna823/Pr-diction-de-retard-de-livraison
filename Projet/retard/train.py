"""Entraîner, comparer, choisir, sauvegarder.

python -m retard.train
"""

import argparse
import json
from datetime import date

import joblib
import pandas as pd

from retard import __version__
from retard.config import FEATURES, FEATURES_V1, TARGET, get_settings
from retard.data import load_data, split
from retard.evaluation import meilleur_seuil, metriques
from retard.models import candidates


def probabilites(modele, df: pd.DataFrame, variables: list[str]):
    """La règle métier a ses propres colonnes ; les autres modèles utilisent « variables »."""
    return modele.predict_proba(df[getattr(modele, "colonnes", variables)])[:, 1]


def comparer(train, validation, variables: list[str] = FEATURES, C: float = 1.0):
    """Apprend chaque modèle sur le passé et le mesure sur la validation, à son meilleur seuil."""
    modeles, resultats = {}, {}
    for nom, modele in candidates(C).items():
        modele.fit(train[variables], train[TARGET])
        proba = probabilites(modele, validation, variables)
        seuil = meilleur_seuil(validation[TARGET], proba)
        modeles[nom] = modele
        resultats[nom] = metriques(validation[TARGET], proba, seuil)
    return modeles, resultats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--C", type=float, default=1.0, help="régularisation de la logistique")
    parser.add_argument(
        "--variables", choices=["v1", "v2"], default="v2", help="v1 : comparaison seulement"
    )
    parser.add_argument("--sans-mlflow", action="store_true", help="ne pas enregistrer les runs")
    args = parser.parse_args()

    settings = get_settings()
    variables = FEATURES if args.variables == "v2" else FEATURES_V1
    train, validation, test = split(load_data(settings.data_path))
    if test.empty or validation.empty:
        raise SystemExit("Données trop courtes : il faut des livraisons jusqu'à l'été 2018.")
    for nom, d in (("entraînement", train), ("validation", validation), ("test", test)):
        print(f"{nom:<13} {len(d):>6} livraisons, {d[TARGET].mean():.1%} en retard")

    modeles, resultats = comparer(train, validation, variables, args.C)
    print("\nComparaison sur la validation (chaque modèle à son meilleur seuil)")
    colonnes = ["seuil", "exactitude", "precision", "rappel", "auc", "ap", "alertes", "cout"]
    print(pd.DataFrame(resultats).T[colonnes].to_string())

    # Le choix se fait sur la validation ; le test ne sert qu'à mesurer, une fois, à la fin.
    choisi = min(resultats, key=lambda n: resultats[n]["cout"])
    print(f"\nModèle retenu : {choisi}")
    modele, y = modeles[choisi], test[TARGET]
    final = {
        nom: metriques(y, probabilites(m, test, variables), resultats[nom]["seuil"])
        for nom, m in modeles.items()
    }
    print("\nMesure finale sur le test (seuils choisis sur la validation)")
    print(pd.DataFrame(final).T[colonnes].to_string())

    info = {
        "version": __version__,
        "date": date.today().isoformat(),
        "modele": choisi,
        "variables": variables,
        "cible": TARGET,
        "seuil": resultats[choisi]["seuil"],
        "transport_recent_j": float(test["transport_recent_j"].iloc[-1]),
        "validation": resultats,
        "test": final,
        # Référence pour détecter la dérive (retard/drift.py)
        "reference": {
            v: {"moyenne": float(train[v].mean()), "ecart_type": float(train[v].std())}
            for v in variables
        },
    }
    if not args.sans_mlflow:
        from retard.tracking import file_md5, log_run

        md5 = file_md5(settings.data_path)
        info["data_md5"] = md5
        print()
        for nom, m in modeles.items():
            params = {"modele": nom, "variables": args.variables, "data_md5": md5}
            params["lignes_train"] = len(train)
            if nom == "regression_logistique":
                params["C"] = args.C
            mesures = {f"val_{k}": v for k, v in resultats[nom].items()}
            if nom == choisi:
                mesures |= {f"test_{k}": v for k, v in final[nom].items()}
            garder = m if nom == choisi and args.variables == "v2" else None
            run_id = log_run(f"{nom}-{args.variables}", params, mesures, garder, train)
            print(f"Run MLflow : {run_id}  {nom}")
            if nom == choisi:
                info["run_id"] = run_id

    if args.variables == "v1":
        print("Version v1 : comparaison seulement, le modèle en service n'est pas remplacé.")
        return
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(modele, settings.model_path)
    settings.info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    if info["seuil"] != settings.threshold:
        print(f"Attention : seuil conseillé {info['seuil']}, seuil en service {settings.threshold}")
    print(f"Modèle écrit dans {settings.model_path}")


if __name__ == "__main__":
    main()
