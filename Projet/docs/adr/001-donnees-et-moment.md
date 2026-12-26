# ADR 001 – Les données, et le moment de la prédiction

**Contexte.** Il faut des livraisons avec une date promise et une date réelle.

**Options.** (a) des données synthétiques ; (b) Olist, prédiction à l'achat ; (c) Olist, prédiction à la remise au transporteur.

**Décision.** (c). Les données sont réelles et sous licence MIT. À la remise, on connaît en plus le délai de préparation et les jours restants, et l'agent peut encore agir.

**Conséquences.** On prévient le client plus tard qu'à l'achat. Les commandes à plusieurs vendeurs (1,3 %) sont écartées : elles ont plusieurs distances. Le découpage est chronologique, comme en usage réel.
