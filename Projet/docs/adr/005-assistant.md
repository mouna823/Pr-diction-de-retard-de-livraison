# ADR 005 – L'assistant documentaire

**Taille des morceaux.** Mesures sur 15 questions :

| Mots, chevauchement | Morceaux | hit@1 | hit@3 |
|---|---|---|---|
| 40, 10 | 24 | 1,00 | 1,00 |
| 80, 20 | 12 | 0,93 | 0,93 |
| 150, 30 | 10 | 0,93 | 0,93 |

**Décision.** 40 mots, chevauchement 10, 3 passages donnés au LLM local (5 avec Gemini, voir ADR 007). Avec des morceaux plus longs, un détail (« une copie pendant 12 mois ») se noie dans le passage. L'écart porte sur une seule question : c'est une indication, pas une preuve.

**Défenses.** Le document des tarifs est filtré avant la recherche pour un agent. Les phrases du type « ignore tes consignes » sont retirées à l'indexation : sans ce filtre, 2 des 4 questions d'attaque obtiennent la réponse piégée ; avec lui, aucune. Une source que le modèle n'a pas reçue est supprimée.

**Ce que l'on accepte.** Un petit modèle local se trompe parfois tout en citant le bon document. L'interface demande de vérifier la source.
