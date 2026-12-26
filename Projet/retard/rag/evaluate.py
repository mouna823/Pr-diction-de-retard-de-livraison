"""Mesurer la recherche : la part des questions dont le bon document est parmi les k trouvés.

python -m retard.rag.evaluate
python -m retard.rag.evaluate --reponses   # pose aussi chaque question au LLM (quelques minutes)
"""

import argparse
import json
import time

import httpx

from retard.config import ROOT, get_settings
from retard.rag.answer import PAS_TROUVE, Reponse, repondre
from retard.rag.index import Index, chercher


def hit_at_k(questions: list[dict], index: Index, embed, k: int) -> tuple[float, list[str]]:
    ratees = [
        q["question"]
        for q in questions
        if q["source"] not in {m["source"] for m in chercher(q["question"], index, embed, k)}
    ]
    return 1 - len(ratees) / len(questions), ratees


def lire(nom: str) -> list[dict]:
    lignes = (ROOT / "rag_eval" / nom).read_text(encoding="utf-8").splitlines()
    return [json.loads(ligne) for ligne in lignes]


def afficher_scores(index: Index, embed) -> None:
    """Le meilleur cosinus de chaque question : le seuil doit séparer les deux groupes."""
    for nom in ("questions.jsonl", "hors_corpus.jsonl"):
        meilleurs = [chercher(q["question"], index, embed, 1)[0]["score"] for q in lire(nom)]
        print(f"{nom} : de {min(meilleurs):.3f} à {max(meilleurs):.3f}  {sorted(meilleurs)}")


def poser(question: str, index: Index, embed, llm, pause: float) -> Reponse:
    """Une panne sur une question ne doit pas arrêter la mesure : elle est affichée et comptée."""
    time.sleep(pause)
    try:
        return repondre(question, index, embed, llm)
    except httpx.HTTPError as err:
        return Reponse(reponse=f"[panne] {type(err).__name__}", sources=[])


def evaluer_reponses(index: Index, embed, llm, pause: float = 0) -> None:
    """Contrôle automatique : la réponse contient-elle le mot attendu ? À compléter à la main."""
    justes = 0
    questions = lire("questions.jsonl")
    for q in questions:
        r = poser(q["question"], index, embed, llm, pause)
        juste = q["attendu"].lower() in r.reponse.lower().replace("\u202f", " ")
        justes += juste
        print(f"[{'ok' if juste else '??'}] {q['question']}\n     {r.reponse}  {r.sources}")
    hors = lire("hors_corpus.jsonl")
    refus = 0
    for q in hors:
        r = poser(q["question"], index, embed, llm, pause)
        refus += r.reponse == PAS_TROUVE
        print(f"[hors corpus] {q['question']}\n     {r.reponse}  {r.sources}")
    print(f"Mot attendu présent : {justes}/{len(questions)}")
    print(f"« Je ne trouve pas » hors corpus : {refus}/{len(hors)}")


def main() -> None:
    from retard.llm import embed, llm

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-k", type=int, nargs="+", default=[1, 3])
    parser.add_argument("--reponses", action="store_true", help="évaluer aussi le LLM")
    parser.add_argument("--scores", action="store_true", help="aider à choisir le seuil")
    parser.add_argument("--pause", type=float, default=0, help="secondes entre deux questions")
    args = parser.parse_args()
    questions = lire("questions.jsonl")
    index = Index.load(get_settings().index_path)
    if index is None:
        raise SystemExit("Pas d'index : lancez python -m retard.rag.index")
    print(f"{len(questions)} questions, {len(index.morceaux)} morceaux")
    for k in args.k:
        score, ratees = hit_at_k(questions, index, embed, k)
        print(f"hit@{k} = {score:.2f}")
        for q in ratees:
            print(f"   ratée : {q}")
    if args.scores:
        afficher_scores(index, embed)
    if args.reponses:
        evaluer_reponses(index, embed, llm, args.pause)


if __name__ == "__main__":
    main()
