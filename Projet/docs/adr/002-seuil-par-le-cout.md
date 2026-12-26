# ADR 002 – Le seuil d'alerte est choisi par le coût

**Contexte.** Un retard manqué coûte 60 DH, une fausse alerte 10 DH (hypothèses du projet, à remplacer par les chiffres de l'entreprise).

**Options.** (a) 0,50 ; (b) le seuil théorique 10 / (10 + 60) = 0,143 ; (c) le seuil le moins cher sur la validation : 0,23.

**Décision.** (c). Sur la validation : 45 870 DH à 0,50, 46 340 DH à 0,14, 40 080 DH à 0,23. Le seuil théorique suppose des probabilités justes ; ici elles sont trop hautes, car l'entraînement contient la crise de février et mars 2018.

**Conséquences.** Peu d'alertes (environ 5 par jour de remise sur le test), donc un rappel faible (0,22). Pour détecter plus de retards, baisser `RETARD_SEUIL` dans `.env` : aucun ré-entraînement n'est nécessaire. Si les coûts changent, refaire `python -m retard.evaluation`.
