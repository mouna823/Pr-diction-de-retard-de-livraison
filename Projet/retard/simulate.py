"""Envoyer à l'API de vraies livraisons de la période de test, pour essayer la surveillance.

python -m retard.simulate --key <clé>
python -m retard.simulate --key <clé> --preparation 6   # 6 jours de préparation en plus
"""

import argparse
import os

from retard.client import RetardClient
from retard.config import ENTREES, get_settings
from retard.data import load_data, split


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--key", default=os.getenv("RETARD_API_KEY"))
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--preparation", type=float, default=0, help="jours ajoutés")
    args = parser.parse_args()

    _, _, test = split(load_data(get_settings().data_path))
    envois = test[ENTREES].sample(args.n, random_state=args.seed)
    envois["delai_preparation_j"] = (envois["delai_preparation_j"] + args.preparation).clip(0, 60)
    envois["jours_restants"] = (envois["jours_restants"] - args.preparation).clip(0, 90)

    envois["meme_etat"] = envois["meme_etat"].astype(bool)

    client = RetardClient(args.url, args.key)
    alertes = sum(client.predict(ligne)["alerte"] for ligne in envois.to_dict("records"))
    print(f"{args.n} livraisons envoyées, {alertes} alertes")


if __name__ == "__main__":
    main()
