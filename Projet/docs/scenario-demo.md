# Scénario de démonstration (8 minutes)

| Temps | Ce que l'on montre | Ce que l'on dit |
|---|---|---|
| 0:00 | Onglet Données : le taux de retard par mois | 6,5 % en moyenne, 20 % en mars 2018 |
| 1:30 | Onglet Prédiction sans clé | 401 : l'API est protégée |
| 2:00 | Avec la clé, le colis proposé | 56 % de risque, alerte ; les raisons : marge et distance |
| 3:00 | Le même colis avec 20 jours restants | plus d'alerte : la marge est la variable qui compte le plus |
| 4:00 | `/docs`, distance de 50 000 km | 422 : refusé avant d'atteindre le modèle |
| 5:00 | MLflow, le run retenu | la V1 échoue sur l'été 2018 ; pourquoi la V2 |
| 6:00 | `simulate --preparation 6`, puis `drift` | la dérive est détectée |
| 7:00 | Assistant : « Que reçoit le client pour un retard de 5 jours ? » | la réponse cite son document |

## Questions probables

- **Pourquoi ne pas annoncer l'exactitude ?** Ne jamais alerter donne déjà 0,970.
- **Pourquoi un découpage chronologique ?** Au hasard, le modèle verrait des colis de la même semaine que ceux du test.
- **La forêt aléatoire est moins chère sur le test : pourquoi ne pas la choisir ?** Le choix se fait sur la validation. Choisir sur le test rendrait sa mesure trop optimiste.
- **Pourquoi un seuil de 0,23 et pas 0,5 ?** Un retard manqué coûte six fois une fausse alerte.
- **Une réponse citée est-elle juste ?** Pas forcément : la citation prouve que le document a été donné, pas que la phrase est vraie.
