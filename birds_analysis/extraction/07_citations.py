# /// script
# requires-python = ">=3.10"
# dependencies = ["duckdb", "pandas", "openpyxl"]
# ///
"""Step 7. Sources to cite: one row per Atlas dataset that gives at least one kept observation.

Output: citations_atlas.csv and citations_atlas.xlsx, with the columns of the CITATIONS file of the
Atlas downloads (function atlas_api.obs_dataset_summary). The citation, the source and the identifier
come from the public Atlas API (no token). The counts, years and licences come from the observations kept
by step 4, so they describe this extraction and not the whole dataset.
A dataset of the export that the API no longer lists gets a citation made of its Atlas fields
(citation_composee = True).
"""
import json
import urllib.request
from pathlib import Path

import duckdb
import pandas as pd

from common import YEAR_MAX, YEAR_MIN, atlas_parquet, data_dir

API = "https://atlas.biodiversite-quebec.ca/api/v4/rpc/obs_dataset_summary"
HERE = Path(__file__).parent
COLUMNS = ["dataset_id", "shareable_data", "dataset", "dataset_publisher", "dataset_creator", "dataset_url_information",
           "dataset_url_download", "dataset_doi", "dataset_license", "count_obs", "count_species", "first_year", "last_year",
           "dataset_source_alias", "dataset_citation", "citation_composee"]


def main():
    d = data_dir()
    con = duckdb.connect()
    con.execute("CREATE TABLE one_sp AS SELECT jeu_de_donnees ds FROM read_csv(?, header=true, all_varchar=true)",
                [str(d / "datasets_une_espece_exclus.csv")])
    con.execute("CREATE TABLE merges AS SELECT nom_origine, nom_retenu FROM read_csv(?, header=true, all_varchar=true)",
                [str(HERE / "name_merges.csv")])
    # Same filters as step 4
    used = con.execute(f"""
        WITH k AS (
          SELECT dataset_name dataset, dataset_publisher, dataset_creator, dataset_doi, license, year_obs,
                 array_to_string(dataset_url_information, '; ') dataset_url_information,
                 array_to_string(dataset_url_download, '; ') dataset_url_download,
                 split_part(valid_scientific_name,' ',1)||' '||split_part(valid_scientific_name,' ',2) sp
          FROM read_parquet('{atlas_parquet().as_posix()}')
          WHERE class='Aves' AND observed_rank IN ('species','subspecies','form','variety')
            AND valid_scientific_name NOT LIKE '%×%' AND valid_scientific_name NOT LIKE '% x %'
            AND year_obs BETWEEN {YEAR_MIN} AND {YEAR_MAX} AND month_obs IS NOT NULL AND day_obs IS NOT NULL
            AND longitude IS NOT NULL AND observation_value <> 0
            AND dataset_name NOT IN (SELECT ds FROM one_sp))
        SELECT dataset, any_value(dataset_publisher) dataset_publisher, any_value(dataset_creator) dataset_creator,
               any_value(dataset_url_information) dataset_url_information, any_value(dataset_url_download) dataset_url_download,
               any_value(dataset_doi) dataset_doi, string_agg(DISTINCT license, ', ' ORDER BY license) dataset_license,
               count(*) count_obs, count(DISTINCT coalesce(m.nom_retenu, k.sp)) count_species,
               min(year_obs) first_year, max(year_obs) last_year
        FROM k LEFT JOIN merges m ON m.nom_origine = k.sp
        GROUP BY dataset ORDER BY count_obs DESC""").df()
    log = pd.read_csv(d / "filter_log.csv")
    kept = int(log.loc[log.etape.str.startswith("6 "), "n"].iloc[0])
    assert used.count_obs.sum() == kept, f"{used.count_obs.sum()} observations here, {kept} in step 4"

    url = f"{API}?min_year={YEAR_MIN}&max_year={YEAR_MAX}&limit_rows=5000"
    req = urllib.request.Request(url, headers={"User-Agent": "mosaic-birds-extraction", "Accept-Profile": "atlas_api"})
    api = pd.DataFrame(json.load(urllib.request.urlopen(req, timeout=300)))
    api = api[["dataset_id", "shareable_data", "dataset", "dataset_source_alias", "dataset_citation"]]
    api = api[api.dataset.isin(used.dataset)]
    twice = api[api.dataset.duplicated(keep=False)]
    assert twice.empty, f"several Atlas datasets with the same title: {sorted(set(twice.dataset))}"
    out = used.merge(api, on="dataset", how="left", validate="one_to_one")
    out["citation_composee"] = out.dataset_citation.isna()
    made = out[["dataset_creator", "dataset", "dataset_publisher", "dataset_doi"]].apply(
        lambda r: ". ".join(str(v) for v in r if pd.notna(v) and str(v).strip()) + ".", axis=1)
    out["dataset_citation"] = out.dataset_citation.fillna(made)
    out = out[COLUMNS]
    out.to_csv(d / "citations_atlas.csv", index=False, encoding="utf-8")
    out.to_excel(d / "citations_atlas.xlsx", index=False)
    print(len(out), "datasets,", int(out.count_obs.sum()), "observations; eBird share",
          round(out.loc[out.dataset.str.contains("eBird"), "count_obs"].sum() / out.count_obs.sum(), 4))
    print("composed citations:", out.loc[out.citation_composee, ["dataset", "dataset_citation"]].to_string(index=False))


if __name__ == "__main__":
    main()
