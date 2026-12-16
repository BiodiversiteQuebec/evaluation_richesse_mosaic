# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "openpyxl"]
# ///
"""Step 5. Read the Liste de la faune vertebree du Quebec (LFVQ, Excel) -> lfvq_birds.csv.

LFVQ_XLSX = path of the LFVQ workbook (first sheet = current list; sheet 'Especes_disparues' = extinct, NOT used).
Output columns: nom_scientifique, ancien_nom (one row per former name, may be empty), nom_francais, origine,
regularite, statut_lemv, sous_espece_pop. Birds only (GRAND_GROUPE = Oiseaux).
Former names (column Anciens_noms_scientifiques, separated by ';') are the synonyms used to match Atlas names.
"""
import os

import pandas as pd

from common import data_dir


def main():
    p = os.environ.get("LFVQ_XLSX")
    if not p:
        raise SystemExit("Set LFVQ_XLSX to the LFVQ workbook.")
    d = pd.read_excel(p, sheet_name=0)
    b = d[d.GRAND_GROUPE == "Oiseaux"]
    rows = []
    for r in b.itertuples():
        olds = [x.strip() for x in str(r.Anciens_noms_scientifiques).split(";") if x.strip() and x.strip() != "nan"] or [""]
        for o in olds:
            rows.append(dict(nom_scientifique=r.Nom_scientifique, ancien_nom=o, nom_francais=r.Nom_francais, origine=r.Origine,
                             regularite=r.Regularite, statut_lemv=r.STATUT_LEMV, sous_espece_pop=r.SOUS_ESPECE_POP))
    out = pd.DataFrame(rows)
    out.to_csv(data_dir() / "lfvq_birds.csv", index=False, encoding="utf-8")
    print(len(b), "bird entries,", len(out), "rows with former names;", out.nom_scientifique.nunique(), "distinct names")


if __name__ == "__main__":
    main()
