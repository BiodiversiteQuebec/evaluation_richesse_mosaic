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

**Sources**

- Observations : export complet d'Atlas du 11 août 2026. eBird en fournit environ 97 %.
- Climat : couches annuelles CaSRv32 d'Ouranos, 1980 à 2023, grille de 10 km.
- Espèces retenues : Liste de la faune vertébrée du Québec, version du 25 mars 2026. Il reste 459 espèces.

## Refaire l'extraction

Il faut [`uv`](https://docs.astral.sh/uv/) et l'export complet d'Atlas, réservé à l'usage interne. Chaque script installe ses propres dépendances.

| Variable | Contenu |
|---|---|
| `MOSAIC_DATA_DIR` | Dossier de travail, hors du dépôt |
| `ATLAS_PARQUET` | Export d'Atlas (par défaut, le plus récent dans `~/data/atlas`) |
| `ATLAS_API_TOKEN` | Jeton de l'API, seulement pour télécharger les polygones |
| `OURANOS_BASE_URL` | Adresse du dossier des couches climatiques |
| `LFVQ_XLSX` | Liste de la faune vertébrée du Québec, en Excel |

Lancer depuis `birds_analysis/extraction/`, **dans cet ordre**. Le script 05 passe avant le 04, qui a besoin de la liste d'espèces :

```bash
uv run 01_regions.py            # polygones et centroïdes
uv run 02_climate.py            # climat moyen par région et par année
uv run 03_species_names.py      # repère les noms en double, ne fusionne rien
uv run 05_lfvq_names.py         # lit la liste d'espèces
uv run 04_build_extraction.py   # fichier principal
uv run 06_mosaic_files.py       # fichiers Y et Xgroup
uv run 07_checks.py             # vérifications
```

Les noms fusionnés et les cas laissés de côté sont expliqués dans [`name_merges.csv`](extraction/name_merges.csv) et [`name_doubtful.csv`](extraction/name_doubtful.csv).

## Lancer l'analyse

Depuis la racine du dépôt :

```bash
export MOSAIC_DATA_DIR=<dossier>
bash birds_analysis/run_birds.sh cadre_eco_1
```

Le calcul roule dans une session `screen` : il continue si la connexion coupe.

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
