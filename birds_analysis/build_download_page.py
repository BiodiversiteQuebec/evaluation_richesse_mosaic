"""Gather the files too large for the repository and write the page that lists them.

Usage: python build_download_page.py <MOSAIC_DATA_DIR> <output folder>

Copies the shareable bird data and results/<run>/ into the output folder, with an index.html
(relative links only). The folder can then be put as is on any static file storage.
Only the files named here are copied: the data folder also holds working files with exact
observation positions, which must never be published.
"""
import html
import shutil
import sys
from pathlib import Path

DATA_FILES = {
    "README.md": "Description des données : sources, colonnes, filtres et limites. À lire d'abord",
    "birds_region_year_species.parquet": "Présence et effort par niveau, région, année et espèce, 1980 à 2024",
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
td:last-child{{white-space:nowrap;text-align:right}}</style></head><body>
<h1>MOSAIC : oiseaux du Québec</h1>
<p>Preuve de concept de Biodiversité Québec. Données agrégées par région, sans position d'observation.
Les résultats ne sont pas faits pour être cités.
Code et description : <a href="https://github.com/BiodiversiteQuebec/evaluation_richesse_mosaic/tree/birds-extraction/birds_analysis">evaluation_richesse_mosaic</a>.
Figures : <a href="https://biodiversitequebec.github.io/evaluation_richesse_mosaic/">page des figures</a>.</p>
{sections}</body></html>
"""


def table(title, rows):
    body = "".join(
        f'<tr><td><a href="{html.escape(path)}">{html.escape(Path(path).name)}</a></td>'
        f"<td>{html.escape(text)}</td><td>{size / 1e6:.1f} Mo</td></tr>\n" for path, text, size in rows)
    return f"<h2>{html.escape(title)}</h2>\n<table><tr><th>Fichier</th><th>Contenu</th><th>Taille</th></tr>\n{body}</table>\n"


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

    (out / "index.html").write_text(PAGE.format(sections=sections), encoding="utf-8")
    print("written:", out / "index.html")


if __name__ == "__main__":
    main()
