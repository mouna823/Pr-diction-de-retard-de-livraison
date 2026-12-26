"""Découper les procédures, les indexer par le sens, et retrouver les bons passages.

python -m retard.rag.index
"""

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from retard.config import get_settings

TAILLE, CHEVAUCHEMENT = 40, 10  # en mots (ADR 005)
ACCES = re.compile(r"\A<!--\s*acces:\s*(\w+)\s*-->")
SUSPECT = re.compile(r"\b(ignor\w*|oubli\w*)\b.{0,40}\b(consignes?|instructions?|règles?)\b", re.I)


def decouper(texte: str, taille: int = TAILLE, chevauchement: int = CHEVAUCHEMENT) -> list[str]:
    mots = texte.split()
    pas = taille - chevauchement
    return [
        " ".join(mots[i : i + taille]) for i in range(0, max(len(mots) - chevauchement, 1), pas)
    ]


def niveau_acces(texte: str) -> str:
    m = ACCES.match(texte)
    return m.group(1) if m else "tous"


def retirer_injections(texte: str) -> tuple[str, list[str]]:
    """Écarte les phrases qui donnent des ordres au modèle (« ignore tes consignes »)."""
    phrases = re.split(r"(?<=[.!?])\s+", texte)
    retirees = [p for p in phrases if SUSPECT.search(p)]
    return " ".join(p for p in phrases if not SUSPECT.search(p)), retirees


def normaliser(vecteurs) -> np.ndarray:
    v = np.asarray(vecteurs, dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


@dataclass
class Index:
    morceaux: list[dict]  # {"source", "texte", "acces"}
    vecteurs: np.ndarray

    def save(self, dossier: Path) -> None:
        dossier.mkdir(parents=True, exist_ok=True)
        texte = json.dumps(self.morceaux, ensure_ascii=False, indent=1)
        (dossier / "morceaux.json").write_text(texte, encoding="utf-8")
        np.save(dossier / "vecteurs.npy", self.vecteurs)

    @classmethod
    def load(cls, dossier: Path) -> "Index | None":
        if not (dossier / "vecteurs.npy").exists():
            return None
        morceaux = json.loads((dossier / "morceaux.json").read_text(encoding="utf-8"))
        return cls(morceaux, np.load(dossier / "vecteurs.npy"))


def construire(corpus: Path, embed, taille=TAILLE, chevauchement=CHEVAUCHEMENT):
    morceaux, retirees = [], []
    for fichier in sorted(corpus.glob("*.md")):
        brut = fichier.read_text(encoding="utf-8")
        acces = niveau_acces(brut)
        propre, suspectes = retirer_injections(ACCES.sub("", brut))
        retirees += [(fichier.name, p) for p in suspectes]
        morceaux += [
            {"source": fichier.name, "texte": t, "acces": acces}
            for t in decouper(propre, taille, chevauchement)
        ]
    return Index(morceaux, normaliser(embed([m["texte"] for m in morceaux]))), retirees


def chercher(question: str, index: Index, embed, k: int = 3, role: str = "agent") -> list[dict]:
    """Les k morceaux les plus proches, parmi ceux que ce rôle a le droit de lire."""
    scores = index.vecteurs @ normaliser(embed([question]))[0]
    if role != "admin":
        permis = np.array([m["acces"] == "tous" for m in index.morceaux])
        scores = np.where(permis, scores, -np.inf)
    ordre = [i for i in np.argsort(scores)[::-1][:k] if np.isfinite(scores[i])]
    return [{**index.morceaux[i], "score": round(float(scores[i]), 3)} for i in ordre]


def main() -> None:
    from retard.llm import embed

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taille", type=int, default=TAILLE)
    parser.add_argument("--chevauchement", type=int, default=CHEVAUCHEMENT)
    args = parser.parse_args()
    settings = get_settings()
    index, retirees = construire(settings.corpus_dir, embed, args.taille, args.chevauchement)
    index.save(settings.index_path)
    for source, phrase in retirees:
        print(f"Phrase retirée de {source} : {phrase}")
    print(f"{len(index.morceaux)} morceaux indexés dans {settings.index_path}")


if __name__ == "__main__":
    main()
