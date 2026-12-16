# Analyse des oiseaux : consignes pour les agents

But, plan, données : voir [README.md](README.md). Choix déjà faits : voir [DECISIONS.md](DECISIONS.md). Choix à faire : voir [QUESTIONS.md](QUESTIONS.md). Règles communes au dépôt : voir [../AGENTS.md](../AGENTS.md).

## Mandat

Preuve de concept alpha, bêta et gamma des oiseaux du Québec avec MOSAIC, calquée sur `fungi_analysis/fitFungi.R`. Commencer par les provinces naturelles (`cadre_eco_1`), puis les régions naturelles (`cadre_eco_2`).

Viser la faisabilité, décrite dans le README. Ne présenter aucun chiffre comme un résultat scientifique.

## Décisions et questions ouvertes

Les choix faits sont dans [DECISIONS.md](DECISIONS.md), les choix à faire dans [QUESTIONS.md](QUESTIONS.md). Lire les deux avant de toucher aux données ou à l'analyse.

- Ne pas revenir sur une décision sans le demander.
- Une nouvelle décision du responsable s'y ajoute avec sa date et sa raison. Une décision changée passe dans « Décisions remplacées ».
- Une question ouverte va dans `QUESTIONS.md`, avec son contexte, les options et une proposition. Une fois tranchée, elle passe dans `DECISIONS.md`.
- Ne pas trancher une question ouverte à la place du responsable.
- Mettre à jour l'état des étapes du plan, dans le README, quand une étape est terminée et vérifiée.

## Pièges connus

- **`niveau` :** toujours filtrer sur une seule valeur.
- **Ordre des lignes :** MOSAIC repère les sites par position. Les lignes de `Y` doivent suivre l'ordre de `Xgroup`, et `sum(Xgroup$n)` doit égaler `nrow(Y)`.
- **`GibbsDA` peut planter** dans `functs/gibbs_mosaic.R` si le nombre d'espèces estimé ne dépasse jamais le nombre observé : `(k+1):N_max` recule alors hors de la matrice. C'est plausible avec les oiseaux. `fitBirds.R` le contourne, sans modifier `functs/`.
- **Une région avec une seule année :** `Y[debut:fin, ]` devient un vecteur. Utiliser `drop = FALSE`.
- **Cœurs :** `fitFungi.R` demande 34 cœurs en dur. Lire plutôt la variable `MOSAIC_CORES`.
- **Ancienne syntaxe Stan :** le modèle compile avec rstan 2.32.7. Stan 2.33 et les versions suivantes refusent la déclaration des tableaux aux lignes 13 et 14 de `mosaic_NegBin.stan`.
- **Noms d'espèces :** ne fusionner deux noms que dans `extraction/name_merges.csv`, avec une raison et une source.

## Script d'analyse

- `fitBirds.R` reste le plus près possible de `fitFungi.R` : mêmes étapes, même ordre, mêmes noms. Marquer toute différence avec `BIRDS:`.
- Enregistrer toute sortie avec `save_table`, `save_plot` ou `save_output` (`outputs.R`), qui choisissent l'emplacement selon la taille.
- Tester un changement avec `simulate_test_data.R` et `MOSAIC_ITER=400` avant de lancer les vraies données.

## Calcul

- Sous Linux, sur le serveur de calcul partagé de l'équipe : vérifier la charge avec `uptime`, se limiter à 15 cœurs, et toujours lancer avec `run_birds.sh`, dans une session `screen`.
- Essayer d'abord des chaînes courtes sur `cadre_eco_1`.
- Enregistrer les résultats de chaque niveau dès qu'il est terminé.

## Avant de présenter un résultat

- Vérifier la convergence : Rhat, taille d'échantillon effective, divergences.
- Comparer la bêta à Jaccard et à Ochiai, comme dans l'article.
- Montrer l'effort de chaque région à côté de sa diversité.
- Essayer plusieurs valeurs de sigma et dire laquelle est montrée.
