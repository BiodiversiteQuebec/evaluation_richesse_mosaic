# Décisions : analyse des oiseaux

Les choix faits pour cette preuve de concept, et pourquoi. Le plan est dans le [README](README.md), et les choix à faire dans [QUESTIONS.md](QUESTIONS.md).

Pour changer une décision, ajouter une ligne datée au tableau « Décisions remplacées » plutôt que d'effacer l'ancienne.

## Analyse

| Date | Décision | Raison |
|---|---|---|
| 2026-12-16 | Un échantillon = une région pendant une année | Choix du responsable du projet. Les données tiennent dans le format de MOSAIC, sans adapter son code |
| 2026-12-16 | Provinces naturelles d'abord (20), puis régions naturelles (93) | Valider la chaîne sur un petit nombre de sites avant le niveau visé |
| 2026-12-16 | Analyse de 2000 à 2023 | Les couches climatiques s'arrêtent en 2023 |
| 2026-12-16 | `fitBirds.R` reste le plus près possible de `fitFungi.R` | On évalue la méthode des auteurs, pas une variante |
| 2026-12-16 | Calculs lancés dans une session `screen` | Ils continuent si la connexion coupe, et on peut s'y rattacher |
| 2026-12-16 | Calcul sur le serveur partagé de l'équipe plutôt que sur Rorqual (Alliance) | Rorqual ne répondait pas, et le calcul est assez léger |

## Données

| Date | Décision | Raison |
|---|---|---|
| 2026-12-16 | Fichier agrégé par niveau, région, année et espèce, sans coordonnées d'observation | Les coordonnées d'observation sont la seule contrainte au partage. La position donnée est le centroïde de la région |
| 2026-12-16 | Fichier de 1980 à 2024, pour les 8 niveaux écologiques | Permet de changer de période ou de niveau sans refaire l'extraction |
| 2026-12-16 | Toutes les sources, jeux restreints compris, et fichier agrégé public | Confirmé par le responsable du projet : le partage de données agrégées n'est pas restreint |
| 2026-12-16 | Jeux à une seule espèce exclus (GPS de fous de Bassan, suivi du huard, etc.) | Ils ajoutent des visites qui ne pouvaient contenir qu'une espèce |
| 2026-12-16 | Doublons potentiels gardés | Toutes les copies portent le drapeau : les exclure effacerait l'espèce. Compter en présence règle le problème |
| 2026-12-16 | Colonnes de visites et de cellules gardées | Elles n'entrent pas dans MOSAIC, mais mesurent l'effort |
| 2026-12-16 | Climat moyen sur toute la région, pas aux points d'observation | Les observations sont concentrées au sud et près des routes |

## Espèces

| Date | Décision | Raison |
|---|---|---|
| 2026-12-16 | Toutes les espèces gardées, sans liste de référence | Choix du responsable du projet. Les oiseaux échappés de captivité ou domestiques comptent donc comme les autres |
| 2026-12-16 | Espèces sensibles gardées | À l'échelle d'une région, l'information est grossière |
| 2026-12-16 | Noms en double fusionnés seulement avec une source | Voir [`name_merges.csv`](extraction/name_merges.csv) et les cas laissés de côté dans [`name_doubtful.csv`](extraction/name_doubtful.csv) |

## Dépôt

| Date | Décision | Raison |
|---|---|---|
| 2026-12-16 | Fork public dans l'organisation BiodiversiteQuebec, code seulement | Garde le lien avec le code des auteurs. Aucune donnée d'entrée n'y entre |
| 2026-12-16 | Sorties en fichiers statiques : dans le dépôt jusqu'à 5 Mo, sur Arbutus au-delà | Les résultats se lisent avec le code, sans alourdir le dépôt |
| 2026-12-16 | Dépôt renommé `evaluation_richesse_mosaic` | Nom en minuscules. C'est le même fork : l'ancienne adresse redirige |
| 2026-12-16 | Page de figures en R Markdown, publiée avec GitHub Pages, sans analyse des résultats | Montrer les mêmes figures que pour les champignons, avec des légendes pour les oiseaux |
| 2026-12-16 | Travail sur `main`, qui publie aussi la page des figures | Choix du responsable du projet. Une seule branche à suivre |

## Décisions remplacées

| Date | Avant | Remplacée par |
|---|---|---|
| 2026-12-16 | Fichier au niveau de l'observation, avec latitude et longitude | Fichier agrégé par région |
| 2026-12-16 | Échantillon = visite, ou cellule × année | Échantillon = région × année |
| 2026-12-16 | Jeux restreints exclus | Toutes les sources |
| 2026-12-16 | Oiseaux échappés de captivité exclus | Toutes les espèces gardées |
| 2026-12-16 | Travail sur la branche `birds-extraction` | Travail sur `main` |
