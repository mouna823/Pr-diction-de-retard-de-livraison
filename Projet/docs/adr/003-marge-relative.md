# ADR 003 – Remplacer « jours restants » par « marge relative »

**Contexte.** La première version (V1) était la moins chère sur la validation (37 390 DH). Sur le test, elle coûtait 52 440 DH : plus que de ne rien faire (33 540 DH). Cause : à l'été 2018 le transport est passé d'environ 11 à 6 jours, et les promesses ont raccourci. « Il reste 8 jours » ne voulait plus dire la même chose.

**Options.** (a) garder V1 ; (b) baisser le nombre d'alertes en montant le seuil ; (c) diviser les jours restants par la durée moyenne du transport des 30 derniers jours.

**Décision.** (c), la V2. Une marge de 2 veut dire « deux fois le temps habituel », en toute saison. Coût sur le test : 28 850 DH.

**Conséquences.** V2 est un peu moins bonne sur la validation (40 080 contre 37 390 DH) : on échange un peu de performance contre de la stabilité. La décision a été prise **après** avoir vu le test : le gain mesuré est donc optimiste. L'API a besoin de la durée récente du transport ; si elle manque, la dernière connue est utilisée.
