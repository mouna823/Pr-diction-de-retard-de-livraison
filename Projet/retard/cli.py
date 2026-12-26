"""La commande retard-predict : une prédiction sans passer par l'API."""

import argparse

from retard.config import get_settings
from retard.predict import Predictor


def main() -> None:
    parser = argparse.ArgumentParser(description="Probabilité de retard d'une livraison")
    parser.add_argument("--distance", type=float, required=True, help="km")
    parser.add_argument("--preparation", type=float, required=True, help="jours de préparation")
    parser.add_argument("--restants", type=float, required=True, help="jours avant la date promise")
    parser.add_argument("--meme-etat", action="store_true")
    parser.add_argument("--poids", type=float, default=1.0, help="kg")
    parser.add_argument("--volume", type=float, default=8.0, help="litres")
    parser.add_argument("--prix", type=float, default=90.0)
    parser.add_argument("--port", type=float, default=17.0)
    parser.add_argument("--articles", type=int, default=1)
    a = parser.parse_args()
    resultat = Predictor.load(get_settings()).predict(
        {
            "distance_km": a.distance,
            "meme_etat": int(a.meme_etat),
            "poids_kg": a.poids,
            "volume_l": a.volume,
            "prix": a.prix,
            "frais_port": a.port,
            "nb_articles": a.articles,
            "delai_preparation_j": a.preparation,
            "jours_restants": a.restants,
        }
    )
    etat = "ALERTE" if resultat["alerte"] else "pas d'alerte"
    print(f"Probabilité de retard : {resultat['probabilite_retard']:.0%} ({etat})")


if __name__ == "__main__":
    main()
