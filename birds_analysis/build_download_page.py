"""Gather the files too large for the repository and write the page that lists them.

Usage: python build_download_page.py <MOSAIC_DATA_DIR> <output folder>

Copies the shareable bird data and results/<run>/ into the output folder, with an index.html
(relative links only). The folder can then be put as is on any static file storage.
Only the files named here are copied: the data folder also holds working files with exact
observation positions, which must never be published.
"""
import csv
import html
import re
import shutil
import sys
from pathlib import Path

DATA_FILES = {
    "README.md": "Description des données : sources, colonnes, filtres et limites. À lire d'abord",
    "birds_region_year_species.parquet": "Présence et effort par niveau, région, année et espèce, 1980 à 2024",
    "citations_atlas.xlsx": "Jeux de données d'Atlas utilisés : citation, licence, nombre d'observations",
    "regions.parquet": "Polygones simplifiés des régions (GeoParquet)",
    "regions_annees.csv": "Effort, climat et nombre d'espèces par région et par année",
    "Y_cadre_eco_1_2000_2023.parquet": "Provinces naturelles : présence par échantillon et par espèce",
    "Xgroup_cadre_eco_1_2000_2023.parquet": "Provinces naturelles : une ligne par région",
    "Y_cadre_eco_2_2000_2023.parquet": "Régions naturelles : présence par échantillon et par espèce",
    "Xgroup_cadre_eco_2_2000_2023.parquet": "Régions naturelles : une ligne par région",
}
RESULT_SUFFIXES = {".rds", ".png", ".csv"}

PAGE = """<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MOSAIC : oiseaux du Québec</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:.4rem .6rem;border-bottom:1px solid #ccc}}
.files td:last-child,.num{{white-space:nowrap;text-align:right}}td{{vertical-align:top;overflow-wrap:anywhere}}</style></head><body>
<h1>MOSAIC : oiseaux du Québec</h1>
<p>Preuve de concept de Biodiversité Québec. Données agrégées par région, sans position d'observation.
Les résultats ne sont pas faits pour être cités.
Code et description : <a href="https://github.com/BiodiversiteQuebec/evaluation_richesse_mosaic/tree/main/birds_analysis">evaluation_richesse_mosaic</a>.
Figures : <a href="https://biodiversitequebec.github.io/evaluation_richesse_mosaic/">page des figures</a>.</p>
{sections}</body></html>
"""

ABOUT = """<h2>Sources</h2>
<h3>Observations d'oiseaux</h3>
<p>Atlas, Biodiversité Québec, export complet du 11 août 2026. Les observations gardées ({n_obs}) viennent de
{n_sets} jeux de données. Pour réutiliser ces données, citer les jeux ci-dessous et respecter leur licence.</p>
<table><tr><th>Citation</th><th>Licence</th><th class="num">Observations</th></tr>
{citations}</table>
<p>{note}Même information en tableur : <a href="data/citations_atlas.xlsx">citations_atlas.xlsx</a>.</p>
<h3>Climat</h3>
<p>Ouranos, <a href="https://io.biodiversite-quebec.ca/stac2/collections/ouranos_past_climate_yearly">climat passé annuel</a>,
catalogue IO de Biodiversité Québec, licence CC-BY 4.0. Couches <code>CaSRv32_P1_AnnMeanTemp</code> (température moyenne annuelle)
et <code>CaSRv32_P12_AnnualPrecip</code> (précipitations annuelles), de 1980 à 2023, sur une grille de 10 km.</p>
<p>Extraction : moyenne de toute la région pour chaque année, où chaque cellule compte selon la part de la région qu'elle couvre.
Température convertie de kelvins en °C. La couche de 2024 est vide.</p>
<p>Lavoie, J., Bourgault, P., Smith, T.J. et al. An ensemble of bias-adjusted CMIP6 climate simulations based on a high-resolution
North American reanalysis. Sci Data 11, 64 (2024). <a href="https://doi.org/10.1038/s41597-023-02855-z">https://doi.org/10.1038/s41597-023-02855-z</a></p>
<h2>Filtres</h2>
<p>Oiseaux identifiés à l'espèce ou plus précisément, de 1980 à 2024, avec une date complète. Les jeux de données à une seule espèce
et les vraies absences sont retirés. Toutes les espèces sont gardées, oiseaux échappés de captivité compris, et aucune observation
n'est retirée à cause d'un drapeau de qualité. Détails :
<a href="https://github.com/BiodiversiteQuebec/evaluation_richesse_mosaic/tree/main/birds_analysis#filtres-appliqués-aux-observations">filtres
et drapeaux de qualité</a>.</p>
"""


def about(citations_csv):
    """Sources and filters. The citations come from extraction/07_citations.py."""
    with open(citations_csv, encoding="utf-8", newline="") as f:
        sets = list(csv.DictReader(f))
    number = lambda n: f"{int(n):,}".replace(",", "&nbsp;")
    link = lambda text: re.sub(r"https?://[^\s<\]]+[^\s<\].,;]", lambda m: f'<a href="{m[0]}">{m[0]}</a>', html.escape(text))
    made = any(s["citation_composee"] == "True" for s in sets)
    rows = "".join(f'<tr><td>{link(s["dataset_citation"])}{" *" if s["citation_composee"] == "True" else ""}</td>'
                   f'<td>{html.escape(s["dataset_license"])}</td><td class="num">{number(s["count_obs"])}</td></tr>\n' for s in sets)
    return ABOUT.format(n_sets=len(sets), n_obs=number(sum(int(s["count_obs"]) for s in sets)), citations=rows,
                        note="* Citation composée à partir des champs d'Atlas, qui n'en fournit pas. " if made else "")


def size_text(size):
    return f"{size / 1e6:.1f} Mo".replace(".", ",") if size >= 1e5 else f"{size / 1e3:.0f} Ko"


def table(title, rows):
    body = "".join(
        f'<tr><td><a href="{html.escape(path)}">{html.escape(Path(path).name)}</a></td>'
        f"<td>{html.escape(text)}</td><td>{size_text(size)}</td></tr>\n" for path, text, size in rows)
    return f"<h2>{html.escape(title)}</h2>\n<table class='files'><tr><th>Fichier</th><th>Contenu</th><th>Taille</th></tr>\n{body}</table>\n"


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    data, out = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser()
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty: give a new folder.")
    (out / "data").mkdir(parents=True)

    rows = []
    for name, text in DATA_FILES.items():
        if not (data / name).exists():
            print("missing, skipped:", name)
            continue
        shutil.copy2(data / name, out / "data" / name)
        rows.append((f"data/{name}", text, (data / name).stat().st_size))
    sections = table("Données", rows)

    results = data / "results"
    for run in sorted(p for p in results.iterdir() if p.is_dir()) if results.exists() else []:
        rows = []
        for f in sorted(run.iterdir()):
            if f.suffix in RESULT_SUFFIXES:
                (out / "results" / run.name).mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, out / "results" / run.name / f.name)
                rows.append((f"results/{run.name}/{f.name}", "Résultat trop volumineux pour le dépôt", f.stat().st_size))
        if rows:
            sections += table(f"Résultats : {run.name}", rows)

    sections += about(data / "citations_atlas.csv")
    (out / "index.html").write_text(PAGE.format(sections=sections), encoding="utf-8")
    print("written:", out / "index.html")


if __name__ == "__main__":
    main()
