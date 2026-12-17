# Diversité des oiseaux du Québec avec MOSAIC

Preuve de concept : estimer la diversité alpha, bêta et gamma des oiseaux par région naturelle du Québec avec le modèle MOSAIC, à partir des observations d'Atlas (Biodiversité Québec).

L'analyse suit celle des champignons ([`fungi_analysis/`](../fungi_analysis/)) de Stolf, Rigon et Dunson. La méthode est décrite dans leur [preprint](../Stolf_Rigon_Dunson_2026_arXiv-2608.11180v3.pdf) ([arXiv:2608.11180](https://arxiv.org/abs/2608.11180)).

**À consulter :** [les figures](https://biodiversitequebec.github.io/evaluation_richesse_mosaic/) · [les données agrégées](https://object-arbutus.alliancecan.ca/d68de45e9bdf42269bb4a5fba19d525f:bq-sandbox/vincent/mosaic-birds/index.html)

**État au 16 décembre 2026 :** les provinces naturelles sont analysées. Les régions naturelles restent à faire.

| Fichier | Contenu |
|---|---|
| `README.md` | But, plan, données, limites |
| [`DECISIONS.md`](DECISIONS.md) | Les choix faits, leur raison et ce qu'ils ont remplacé |
| [`QUESTIONS.md`](QUESTIONS.md) | Ce qui reste à trancher, avec les options |
| [`AGENTS.md`](AGENTS.md) | Consignes pour les agents, pièges du code |
| [`extraction/`](extraction/) | Scripts qui produisent les données |
| [`fitBirds.R`](fitBirds.R), [`outputs.R`](outputs.R), [`run_birds.sh`](run_birds.sh) | Analyse, stockage des sorties, lancement dans `screen` |
| `results/` | Tableaux et figures, un dossier par analyse |
| [`figures_oiseaux.Rmd`](figures_oiseaux.Rmd) | Source de la [page des figures](https://biodiversitequebec.github.io/evaluation_richesse_mosaic/) |

## Ce qu'on cherche à savoir

| Mesure | Question | Dans MOSAIC |
|---|---|---|
| **Alpha** | Combien d'espèces dans chaque région ? | Courbe de raréfaction par région, avec incertitude |
| **Bêta** | À quel point deux régions diffèrent-elles ? | Indice entre chaque paire de régions, comparé à Jaccard et Ochiai |
| **Gamma** | Combien d'espèces en tout ? | Nombre total d'espèces, y compris celles jamais observées |

Le but est de vérifier que la chaîne fonctionne et que les résultats sont plausibles. Les chiffres ne sont pas faits pour être cités.

## Plan

| Étape | État |
|---|---|
| 1. Installer R et tester MOSAIC sur un extrait des champignons | Fait |
| 2. Extraire et agréger les observations d'oiseaux | Fait |
| 3. Partager le fichier agrégé avec l'équipe | Fait |
| 4. Écrire le script d'analyse, d'après `fungi_analysis/fitFungi.R` | Fait |
| 5. Analyser les provinces naturelles | Fait |
| 6. Analyser les régions naturelles | À faire |
| 7. Publier les figures, les mêmes que pour les champignons | Fait pour les provinces naturelles |
| 8. Décider avec l'équipe s'il faut aller plus loin | À faire |

### Deux niveaux d'ambition

Le plan vise la faisabilité. Le résultat scientifique est une suite possible, à décider à l'étape 8.

| | Faisabilité | Résultat scientifique |
|---|---|---|
| **Question** | Est-ce que ça fonctionne, et est-ce plausible ? | Quelle est la diversité de chaque région, avec quelle incertitude ? |
| **Effort inégal** | Montré à côté des résultats | Corrigé, avec un test à effort égal |
| **Échantillon** | Région × année | Comparé à d'autres définitions (visite, cellule × année) |
| **Sigma** | Une valeur (0,6, comme dans l'article) | Plusieurs valeurs comparées |
| **Validation** | Convergence de base, comparaison à Jaccard et Ochiai | Diagnostics complets, prédiction sur des données cachées, comparaison à Chao2, revue écologique |
| **Livrable** | Page de figures | Méthode documentée, chiffres défendables |
| **Limite** | Aucun chiffre à citer | Les biais d'eBird restent (routes, sud, espèces faciles à voir) |

## Des champignons aux oiseaux

| | Champignons (article) | Oiseaux (ici) |
|---|---|---|
| **Site** | 34 stations de l'hémisphère Nord | Région du cadre écologique : 20 provinces naturelles, puis 93 régions naturelles |
| **Échantillon** | Un prélèvement d'air | Une région pendant une année |
| **Échantillons par site** | 12 à 103 | 24 au plus (2000 à 2023) |
| **Covariables** | Latitude, température et son carré, précipitations, vent | Latitude, température et son carré, précipitations |

## Données

Les données ne sont **pas** dans ce dépôt. On peut [les télécharger](https://object-arbutus.alliancecan.ca/d68de45e9bdf42269bb4a5fba19d525f:bq-sandbox/vincent/mosaic-birds/index.html). L'extraction les écrit dans le dossier indiqué par `MOSAIC_DATA_DIR`.

| Fichier | Contenu |
|---|---|
| `birds_region_year_species.parquet` | Une ligne par niveau × région × année × espèce, de 1980 à 2024 |
| `regions.parquet` | Polygones simplifiés des régions, pour les cartes |
| `regions_annees.csv` | Effort, climat et nombre d'espèces par région et par année |
| `citations_atlas.xlsx` | Les 34 jeux de données d'Atlas utilisés : citation, licence, nombre d'observations |
| `Y_<niveau>_2000_2023.parquet` | Présence (1) ou absence (0) : échantillons en lignes, espèces en colonnes |
| `Xgroup_<niveau>_2000_2023.parquet` | Une ligne par région : position, climat, nombre d'échantillons |

`Y` et `Xgroup` jouent le même rôle que dans `fungi_analysis/fitFungi.R`.

**Colonnes du fichier principal**

| Colonne | Contenu |
|---|---|
| `niveau`, `niveau_nom` | Niveau écologique (voir plus bas) |
| `region_id`, `region_nom` | Région |
| `annee`, `espece`, `nom_fr` | Année et espèce |
| `visites_espece`, `visites_total` | Visites avec l'espèce, et toutes les visites. Une visite : même lieu, même date |
| `cellules_espece`, `cellules_total` | Hexagones où l'espèce est vue, et tous les hexagones visités |
| `n_obs` | Nombre d'observations |
| `lat`, `long` | Centroïde de la région, jamais la position d'une observation |
| `temp_moy`, `prec_moy` | Température (°C) et précipitations (mm) de l'année, en moyenne sur la région. Vides en 2024 |
| `sensible` | Espèce sensible selon Atlas |

> ⚠️ **Filtrer sur un seul `niveau` à la fois.** Chaque observation est comptée une fois par niveau : additionner les niveaux la compterait plusieurs fois.

**Visites et cellules : deux mesures de l'effort**

- **Visites :** à quelle fréquence une espèce est vue. Un lieu très fréquenté pèse lourd.
- **Cellules :** sur quelle étendue elle est vue. Un lieu très fréquenté compte pour une seule cellule. Les cellules sont les hexagones `hex_20` d'Atlas, d'environ 123 km² (12 km de large).

Ni les unes ni les autres n'entrent dans MOSAIC, qui reçoit seulement la présence par région et par année. Elles servent à mesurer l'effort et à vérifier si les résultats en dépendent.

**Niveaux**

- `cadre_eco_1` à `cadre_eco_3` : province naturelle, région naturelle, ensemble physiographique.
- `dom_bio_1` à `dom_bio_5` : zone de végétation, sous-zone, domaine bioclimatique, sous-domaine, région écologique.

## Filtres appliqués aux observations

| Étape | Observations restantes |
|---|---|
| Oiseaux (classe Aves) de l'export d'Atlas | 42 486 199 |
| Identifiés à l'espèce ou plus précisément (sous-espèces ramenées à l'espèce) | 42 391 820 |
| Sans les 23 jeux de données à une seule espèce (GPS de fous de Bassan, suivi du huard, etc.) | 42 131 511 |
| Années 1980 à 2024 | 41 243 653 |
| Date complète | 41 205 585 |
| Sans les vraies absences (valeur de 0) | **41 204 487** |

Toutes les espèces sont gardées, oiseaux échappés de captivité et domestiques compris : 535 de 1980 à 2024, dont 506 de 2000 à 2023, la période analysée.

### Drapeaux de qualité

Atlas pose des drapeaux sur les observations douteuses ou particulières. **Aucune observation n'est retirée à cause d'un drapeau.** Voici ceux que portent les observations gardées, et ce qu'on en fait :

| Drapeau | Observations | Espèces | Traitement |
|---|---|---|---|
| `POTENTIAL_DUPLICATED_OCCURRENCE` : même espèce, même lieu, même date | 17 566 364 (43 %) | 479 | Gardées. Toutes les copies portent le drapeau : les retirer effacerait l'espèce. Compter une espèce une seule fois par visite annule l'effet des copies, sauf dans `n_obs` |
| `TAXON_CONFLICTING_ACCEPTED` et `TAXON_NOT_UNIQUE_ACCEPTED` : le nom valide change selon la source | 1 752 661 (4 %) | 102 | Gardées. Les noms en double ont été cherchés avec GBIF, et trois sont fusionnés (voir [`name_merges.csv`](extraction/name_merges.csv)) |
| `TAXON_SENSITIVE` : espèce sensible | 647 912 (2 %) | 30 | Gardées : à l'échelle d'une région, l'information est grossière. Signalées par la colonne `sensible` |
| Drapeaux techniques de GBIF : `FOOTPRINT_WKT_MISMATCH`, `IDENTIFIED_DATE_INVALID`, `BASIS_OF_RECORD_INVALID`, `MULTIMEDIA_DATE_INVALID`, `TYPE_STATUS_INVALID`, `COORDINATE_UNCERTAINTY_METERS_INVALID`, `MODIFIED_DATE_INVALID` | 1 à 94 chacun | 1 à 55 | Gardées. Ils ne touchent ni l'espèce, ni l'année |

Les drapeaux d'Atlas sur l'aire de répartition (`OUT_OF_RANGE_MAPS`), la date douteuse (`DOUBTFUL_TIMESTAMP`) et les lieux imprécis (`ARTIFICIAL_HOTSPOT`) n'apparaissent sur aucun oiseau de cet export. Leur absence ne prouve pas que ces problèmes n'existent pas.

## Sources

### Observations d'oiseaux

Atlas, Biodiversité Québec, export complet du 11 août 2026. Les observations gardées viennent de **34 jeux de données**, et eBird en fournit 98 %. Les six plus gros :

| Jeu de données | Observations | Licence |
|---|---|---|
| EOD – eBird Observation Dataset | 40 342 819 | CC-BY-4.0 |
| Atlas des Oiseaux Nicheurs du Québec | 632 379 | Convention d'utilisation |
| iNaturalist Research-grade Observations | 130 388 | CC-BY-4.0, CC-BY-NC-4.0 ou CC0-1.0, selon l'observation |
| Réseau de suivi de la biodiversité du Québec | 35 266 | CC-BY-NC-4.0 |
| Great Backyard Bird Count | 30 856 | CC0-1.0 |
| Birda - Global Observation Dataset | 11 658 | CC-BY-4.0 |

**Pour citer ces données**, utiliser la citation de chaque jeu. Les 34 sont sur la [page de téléchargement](https://object-arbutus.alliancecan.ca/d68de45e9bdf42269bb4a5fba19d525f:bq-sandbox/vincent/mosaic-birds/index.html), et dans `citations_atlas.xlsx`, au même format que le fichier `CITATIONS` des téléchargements d'Atlas.

### Climat

| | |
|---|---|
| **Source** | Ouranos, [climat passé annuel](https://io.biodiversite-quebec.ca/stac2/collections/ouranos_past_climate_yearly), catalogue IO de Biodiversité Québec. Licence CC-BY 4.0 |
| **Couches** | `CaSRv32_P1_AnnMeanTemp` (température moyenne annuelle) et `CaSRv32_P12_AnnualPrecip` (précipitations annuelles), une par année de 1980 à 2023, grille de 10 km |
| **Extraction** | Moyenne de toute la région, pour chaque année. Chaque cellule compte selon la part de la région qu'elle couvre. Température convertie de kelvins en °C |
| **Dans le modèle** | Moyenne des années échantillonnées de la région, de 2000 à 2023 |
| **Limite** | La couche de 2024 est vide. L'analyse s'arrête donc en 2023 |
| **Citation** | Lavoie, J., Bourgault, P., Smith, T.J. et al. (2024). *An ensemble of bias-adjusted CMIP6 climate simulations based on a high-resolution North American reanalysis*. Scientific Data 11, 64. https://doi.org/10.1038/s41597-023-02855-z |

### Régions

Cadre écologique de référence et domaines bioclimatiques du Québec, polygones d'Atlas simplifiés à environ 100 m, téléchargés le 16 décembre 2026.

## Refaire l'extraction

Il faut [`uv`](https://docs.astral.sh/uv/) et l'export complet d'Atlas, réservé à l'usage interne. Chaque script installe ses propres dépendances.

| Variable | Contenu |
|---|---|
| `MOSAIC_DATA_DIR` | Dossier de travail, hors du dépôt |
| `ATLAS_PARQUET` | Export d'Atlas (par défaut, le plus récent dans `~/data/atlas`) |
| `ATLAS_API_TOKEN` | Jeton de l'API, seulement pour télécharger les polygones |
| `OURANOS_BASE_URL` | Adresse du dossier des couches climatiques |

Lancer depuis `birds_analysis/extraction/`, dans cet ordre :

```bash
uv run 01_regions.py            # polygones et centroïdes
uv run 02_climate.py            # climat moyen par région et par année
uv run 03_species_names.py      # repère les noms en double, ne fusionne rien
uv run 04_build_extraction.py   # fichier principal
uv run 05_mosaic_files.py       # fichiers Y et Xgroup
uv run 06_checks.py             # vérifications
uv run 07_citations.py          # citation de chaque jeu de données utilisé
```

Les scripts 04 à 06 ont pris 28 minutes sur un poste de travail.

Les noms fusionnés et les cas laissés de côté sont expliqués dans [`name_merges.csv`](extraction/name_merges.csv) et [`name_doubtful.csv`](extraction/name_doubtful.csv).

## Lancer l'analyse

Depuis la racine du dépôt :

```bash
export MOSAIC_DATA_DIR=<dossier>
bash birds_analysis/run_birds.sh cadre_eco_1
```

Le calcul roule dans une session `screen` : il continue si la connexion coupe.

**Temps requis :** 7 min 46 s pour les provinces naturelles, du chargement des données aux figures (16 décembre 2026, 15 cœurs, Intel Xeon E5-2660 v3 à 2,6 GHz). Les régions naturelles, presque cinq fois plus nombreuses, seront plus longues : le temps n'est pas encore mesuré.

| Pour | Commande |
|---|---|
| Suivre le calcul | `screen -r mosaic_birds`, puis Ctrl-A et D pour sortir sans l'arrêter |
| L'arrêter | `screen -S mosaic_birds -X quit` |
| Lire le journal | `MOSAIC_DATA_DIR/logs/` ; il finit par `RUN_OK` ou `RUN_FAILED` |
| Enchaîner plusieurs analyses | `bash birds_analysis/run_birds.sh cadre_eco_1 cadre_eco_1:10 cadre_eco_2` (`:10` = au moins 10 visites par région-année) |

| Réglage | Effet | Par défaut |
|---|---|---|
| Argument | Niveau : `cadre_eco_1` ou `cadre_eco_2` | `cadre_eco_1` |
| `MOSAIC_CORES` | Nombre de cœurs | 15 |
| `MOSAIC_MIN_VISITS` | Retire les régions-années qui ont moins de visites. `run_birds.sh` le règle avec `niveau:minimum` | 0 |
| `MOSAIC_ITER` | Itérations du modèle. Toute autre valeur que 2000 est un essai, gardé hors du dépôt | 2000 |

[`fitBirds.R`](fitBirds.R) suit `fitFungi.R` étape par étape, avec les mêmes noms. Les différences sont marquées `BIRDS:` dans le code. Pour les voir toutes :

```bash
git diff --no-index fungi_analysis/fitFungi.R birds_analysis/fitBirds.R
```

Pour essayer le script sans les vraies données, [`simulate_test_data.R`](simulate_test_data.R) en crée de fausses, au même format.

### Où vont les sorties

| Taille | Emplacement | Exemples |
|---|---|---|
| Jusqu'à 5 Mo | `birds_analysis/results/<analyse>/`, dans le dépôt | Tableaux, figures |
| Plus de 5 Mo | `MOSAIC_DATA_DIR/results/<analyse>/`, puis Arbutus | Tirages du modèle |

Le fichier `outputs.csv` de chaque analyse donne la taille et l'emplacement de chaque sortie.

| Sortie | Contenu |
|---|---|
| `alpha.csv`, `alpha_effort.png` | Espèces observées par région, prédites après 10 ans de plus, et effort |
| `beta.csv`, `comp_betadiv_oc.png`, `betadiv_sigma.png`, `density_beta.png` | Différence entre chaque paire de régions |
| `gamma.csv` | Nombre total d'espèces, avec incertitude |
| `covariates.csv` | Effet de la latitude, de la température et des précipitations |
| `shared_species.png`, `birds_sigma_group.png` | Courbes d'espèces partagées et de raréfaction |
| `diagnostics.csv` | Convergence du modèle |

[`build_download_page.py`](build_download_page.py) rassemble les gros fichiers et les données agrégées avec une page qui les liste, prête à déposer sur Arbutus.

### Refaire la page des figures

La page reprend les figures de `results/cadre_eco_1/`, sans rien recalculer. Depuis la racine du dépôt :

```bash
Rscript -e 'rmarkdown::render("birds_analysis/figures_oiseaux.Rmd", output_file = "index.html", output_dir = "docs")'
```

GitHub publie le contenu de `docs/`.

## Environnement R

R 4.5 sous Linux. MOSAIC utilise `mclapply`, qui ne se parallélise pas sous Windows. [`env/install_packages.R`](../env/install_packages.R) installe tous les paquets à des versions fixes (15 janvier 2026), pour Ubuntu 20.04.

## Limites à garder en tête

- **L'effort a beaucoup augmenté.** Il y a plus de 40 fois plus d'observations en 2024 qu'en 1980. Le modèle suppose que les échantillons d'une région se valent, alors qu'une année récente est bien mieux couverte qu'une année ancienne.
- **L'effort varie beaucoup d'une région à l'autre.** Le sud est très visité, le nord très peu. Les colonnes `visites_total` et `cellules_total` servent à le vérifier.
- **Toutes les années comptent autant.** Une année du Nord avec quelques visites seulement est un échantillon au même titre qu'une année du Sud avec plus de 100 000 visites.
- **Une absence n'est pas une preuve.** Les données disent ce qui a été vu, pas ce qui a été cherché sans succès.
- **Le paramètre sigma ne s'estime pas.** Il règle la part attribuée à la détection. On le fixe, puis on compare plusieurs valeurs.
- **Les courbes de `birds_sigma_group.png` partent trop haut.** Comme dans le code des champignons, elles supposent au départ 30 % d'espèces de plus que l'observé. Elles servent à comparer les valeurs de sigma entre elles. Pour la richesse, voir `alpha.csv`.
- **Peu d'espèces restent à découvrir.** L'estimation de gamma risque d'être proche du nombre déjà observé.

## Citer la méthode

Stolf, F., Rigon, T. et Dunson, D. B. (2026). *Bayesian inference on beta diversity via feature allocation models*. arXiv:2608.11180v3. Le PDF est redistribué sans modification, sous licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
