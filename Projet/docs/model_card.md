# Fiche du modèle – retard de livraison

Version : 1.1.0 · Seuil utilisé : 0,23

| | |
|---|---|
| Modèle | Régression logistique sur 9 variables standardisées (scikit-learn 1.9.1) |
| Rôle | Estimer le risque de retard d'un colis au moment de sa remise au transporteur |
| Utilisateur | L'agent d'expédition, qui garde la décision |
| Données | Olist, 94 179 livraisons au Brésil (octobre 2016 à août 2018), licence MIT |
| Empreinte des données (md5) | `6c3015993f75e517920ad8573668b72b` |
| Run MLflow | `76864429875b429da9d2ce6a81c3d82a` (identifiant nouveau à chaque entraînement) |

## Résultats

| Jeu | Livraisons | Retards | AUC | Rappel | Précision | Coût | Coût sans modèle |
|---|---|---|---|---|---|---|---|
| Validation (avril, mai 2018) | 13 444 | 818 | 0,787 | 0,337 | 0,267 | 40 080 DH | 49 080 DH |
| Test (juin à août 2018) | 18 411 | 559 | 0,830 | 0,220 | 0,314 | 28 850 DH | 33 540 DH |

Sur le test : 123 retards signalés, 436 manqués, 269 fausses alertes, 17 583 livraisons à l'heure sans alerte.

## Ce qui compte pour le modèle

Effet d'un écart-type sur le logit : marge relative −1,349 ; même État −0,630 ; distance +0,408 ; délai de préparation +0,183 ; les cinq autres variables pèsent moins de 0,11.

## Ce que le modèle ne sait pas faire

- Il manque près de quatre retards sur cinq au seuil le moins cher.
- Il ne connaît ni la météo, ni les grèves, ni le transporteur.
- Il a appris sur des livraisons brésiliennes, jusqu'au 31 mars 2018 : ailleurs, ou plus tard, rien n'est garanti.
- Ses probabilités sont trop hautes quand les retards deviennent rares.

## Usages à éviter

Refuser une livraison, juger un vendeur ou un client, promettre une date.

## Surveillance

`python -m retard.drift` compare les livraisons reçues à celles de l'entraînement. Ré-entraîner si une variable dérive de plus de 0,5 écart-type, et au moins une fois par trimestre.
