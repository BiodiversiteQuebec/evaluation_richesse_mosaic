# evaluation_richesse_mosaic : consignes pour les agents

Fork de [federicastolf/MOSAIC](https://github.com/federicastolf/MOSAIC) par Biodiversité Québec, pour évaluer le modèle MOSAIC sur des données du Québec. Le [README.md](README.md) est celui des auteurs d'origine.

## Contenu

| Dossier ou fichier | Origine | Rôle |
|---|---|---|
| `functs/`, `fungi_analysis/`, `simulations/`, `example.R`, `README.md` | Auteurs de MOSAIC | Modèle, analyse des champignons, simulations |
| [`birds_analysis/`](birds_analysis/) | Biodiversité Québec | Oiseaux du Québec par région naturelle ([consignes](birds_analysis/AGENTS.md), [décisions](birds_analysis/DECISIONS.md), [questions ouvertes](birds_analysis/QUESTIONS.md)) |
| `env/` | Biodiversité Québec | Installation des paquets R |
| `docs/` | Biodiversité Québec | [Page des figures](https://biodiversitequebec.github.io/evaluation_richesse_mosaic/), produite par `birds_analysis/figures_oiseaux.Rmd`. Ne pas la modifier à la main |
| [`Stolf_Rigon_Dunson_2026_arXiv-2608.11180v3.pdf`](Stolf_Rigon_Dunson_2026_arXiv-2608.11180v3.pdf) | Auteurs de MOSAIC, CC BY 4.0 | Description de la méthode |

## Règles

- **Le dépôt est public.** N'y mettre aucune donnée d'entrée, aucun jeton, aucun chemin personnel ni nom de serveur. Les données vivent hors du dépôt, dans `MOSAIC_DATA_DIR`.
- **Ne pas modifier les fichiers d'origine.** Adapter une fonction dans `birds_analysis/`, pour pouvoir suivre les mises à jour des auteurs (remote `upstream`).
- **Le code d'origine n'a pas de licence.** Ne pas le copier dans un autre dépôt sans l'accord des auteurs.
- **Aucun commit ni push sans demande explicite.** Le travail se fait sur `main`, qui publie aussi la page des figures.
- Code, commits et branches en anglais ; documentation en français.

## Lancer les scripts R

Les scripts d'origine utilisent des chemins relatifs : les lancer depuis la racine du dépôt.

## Le modèle en bref

- `functs/mosaic_NegBin.stan` estime l'effet des covariables et la variabilité de chaque site, à partir du nombre d'échantillons où chaque espèce est présente.
- `genNNegBinom` en tire le nombre total d'espèces, observées ou non.
- `gibbs_mosaic_parallel` sépare occupation et détection, pour un sigma fixé.
- `BetaDiversity_Mat` calcule la diversité bêta entre chaque paire de sites à partir des probabilités d'occupation.

Pour toute question de méthode, lire le preprint plutôt que de deviner.
