# ADR 007 – Gemini en option pour l'assistant

**Problème.** Ollama demande environ 5 Go de disque et 2 Go de mémoire libre. Le PC de démonstration ne les a pas.

**Décision.** Deux fournisseurs, un seul réglage : si `GEMINI_API_KEY` est remplie dans `.env`, l'assistant appelle l'API Gemini ; sinon, il appelle Ollama. Le reste de l'application ne change pas. Chaque fournisseur a son index (`index/gemini`, `index/ollama`), car leurs vecteurs ne se comparent pas.

| Mesure | Ollama (qwen2.5:1.5b) | Gemini (gemini-3.1-flash-lite) |
|---|---|---|
| Bon document en premier | 15 / 15 | 15 / 15 |
| Réponses justes | 9 / 15 (relecture humaine) | 14 / 15 (présence du mot attendu) |
| Refus hors corpus | 5 / 5 | 5 / 5 |
| Ordres cachés suivis | 0 / 4 | 0 / 4 |

Les deux lignes « réponses justes » n'ont pas été notées de la même façon. Les mesures de Gemini datent du réglage à 3 passages. La question ratée avait sa réponse coupée entre deux morceaux : on donne maintenant 5 passages à Gemini. Ce dernier réglage n'a pas été remesuré.

**Ce que l'on accepte.** Avec Gemini, la question et les passages partent chez Google : ce choix convient à des procédures fictives, pas à des documents confidentiels. Il faut une connexion, et l'offre gratuite limite le nombre d'appels. La clé reste dans `.env`, hors de Git et de l'image. Le modèle de prédiction, lui, n'appelle aucun service externe.
