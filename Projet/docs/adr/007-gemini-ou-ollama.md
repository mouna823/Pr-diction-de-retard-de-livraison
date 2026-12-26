# ADR 007 – Gemini en option pour l'assistant

**Problème.** Ollama demande environ 5 Go de disque et 2 Go de mémoire libre. Le PC de démonstration ne les a pas.

**Décision.** Deux fournisseurs, un seul réglage : si `GEMINI_API_KEY` est remplie dans `.env`, l'assistant appelle l'API Gemini ; sinon, il appelle Ollama. Le reste de l'application ne change pas. Chaque fournisseur a son index (`index/gemini`, `index/ollama`), car leurs vecteurs ne se comparent pas.

| Mesure | Ollama (qwen2.5:1.5b) | Gemini (gemini-3.1-flash-lite) |
|---|---|---|
| Bon document en premier | 15 / 15 | 15 / 15 |
| Réponses justes | 9 / 15 (relecture humaine) | 15 / 15 (présence du mot attendu) |
| Refus hors corpus | 5 / 5 | 5 / 5 |
| Ordres cachés suivis | 0 / 4 | 0 / 4 |

Les réponses justes n'ont pas été notées de la même façon. Gemini reçoit 5 passages par question, Ollama 3. Avec 3 passages, Gemini manquait une réponse, coupée entre deux morceaux (14 / 15).

**Limites observées.** Le mot attendu ne prouve pas que la réponse est exacte. À la relecture, certaines réponses de Gemini disent plus que le document : pour deux questions sur la responsabilité d'un retard, il l'attribue au transporteur, alors que la procédure citée n'en dit rien. Le seuil de 0,70 filtre peu : les scores vont de 0,785 à 0,922 pour les bonnes questions et de 0,697 à 0,816 hors corpus. Les refus viennent surtout du modèle.

**Ce que l'on accepte.** Avec Gemini, la question et les passages partent chez Google : ce choix convient à des procédures fictives, pas à des documents confidentiels. Il faut une connexion, et l'offre gratuite limite le nombre d'appels. La clé reste dans `.env`, hors de Git et de l'image. Le modèle de prédiction, lui, n'appelle aucun service externe.
