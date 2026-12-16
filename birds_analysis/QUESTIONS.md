# Questions ouvertes : analyse des oiseaux

Ce qui reste à trancher. Une fois la réponse donnée, la question passe dans [DECISIONS.md](DECISIONS.md), avec sa date et sa raison, et on la retire d'ici.

| Question | Bloque | Qui tranche |
|---|---|---|
| 1. Faut-il un minimum de visites par région-année ? | L'interprétation des régions du Nord | Responsable du projet |
| 2. Quelles valeurs de sigma comparer ? | Rien : on commence avec 0,6 | Responsable du projet |
| 3. Faut-il viser un résultat scientifique ? | La suite, après les premières figures | Équipe |
| 4. Faut-il récupérer quelques espèces exclues à cause de leur nom ? | Rien : très peu d'observations | Responsable du projet |

## 1. Faut-il un minimum de visites par région-année ?

**Contexte.** Chaque région-année compte comme un échantillon, peu importe l'effort. En 2020, la péninsule d'Ungava repose sur environ 6 visites, et les Basses-terres du Saint-Laurent sur près de 119 000.

**Ce que ça change.** Dans une année peu visitée, beaucoup d'espèces présentes ne sont pas vues. Le modèle peut y voir une région pauvre ou très différente des autres, alors qu'elle est surtout peu visitée.

| Option | Gain | Coût |
|---|---|---|
| Aucun minimum | Garde toutes les régions | Effort et diversité se confondent au Nord |
| Minimum bas (10 visites) | Retire les cas extrêmes | Moins d'années au Nord |
| Minimum plus élevé (30 visites) | Échantillons plus comparables | Peut faire disparaître des régions entières |

**Proposition.** Faire un premier essai sans minimum, puis avec 10 et 30, et comparer.

**Ce que chaque minimum retirerait, de 2000 à 2023**

| | Régions-années | Moins de 10 visites | Moins de 30 visites |
|---|---|---|---|
| Provinces naturelles | 400 | 112 (28 %) | 147 (37 %) |
| Régions naturelles | 1 476 | 455 (31 %) | 648 (44 %) |

Le script accepte ce minimum avec `MOSAIC_MIN_VISITS`.

## 2. Quelles valeurs de sigma comparer ?

**Contexte.** Sigma règle la part des absences attribuée à une détection manquée. Les données ne permettent pas de l'estimer : il faut le fixer. Près de 1, presque tout ce qui est présent est vu. Près de 0, la plupart des absences sont des oiseaux présents, mais manqués.

**Ce que ça change.** La diversité bêta, et les courbes qui tiennent compte de la détection. L'estimation de gamma n'en dépend pas.

**Dans l'article.** Les figures principales utilisent 0,6. Le code des champignons compare aussi 0,3 et 0,9 pour la bêta.

**Proposition.** 0,6 pour la preuve de concept, puis 0,3 et 0,9 pour voir si les conclusions tiennent.

## 3. Faut-il viser un résultat scientifique ?

**Contexte.** Le plan vise la faisabilité. Les deux niveaux d'ambition sont comparés dans le [README](README.md#deux-niveaux-dambition).

**Ce que ça change.** Il faudrait corriger l'effort inégal, comparer plusieurs définitions d'un échantillon, valider les prédictions et obtenir une revue écologique.

**Proposition.** Décider en équipe, avec les figures des provinces naturelles en main.

## 4. Faut-il récupérer quelques espèces exclues à cause de leur nom ?

**Contexte.** Le filtre par la Liste de la faune vertébrée retire 76 noms, soit 5 036 observations sur 41 millions. La plupart sont des oiseaux échappés ou domestiques. Quelques-uns pourraient être une espèce de la liste, sous un autre nom.

| Nom exclu | Visites, 2000-2023 | Espèce possible dans la liste |
|---|---|---|
| *Melanitta fusca* | 32 | *Melanitta deglandi* |
| *Anas carolinensis* | 31 | *Anas crecca* |

**Ce que ça change.** Presque rien : les deux espèces possibles sont déjà bien représentées.

**Proposition.** Les laisser exclues.
