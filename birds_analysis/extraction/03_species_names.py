# /// script
# requires-python = ">=3.10"
# dependencies = ["duckdb"]
# ///
"""Step 3. Look for bird names that could be the same species (double names).

For every bird name kept at species level or below, ask GBIF's backbone (species/match) for the
accepted species. Two Atlas names that GBIF resolves to the same accepted species are LISTED here as
candidates. Nothing is merged automatically: only name_merges.csv (curated by hand, with a source
and a reason) is applied by step 4.
Output: species_name_check.csv, name_candidates.csv (in $MOSAIC_DATA_DIR). GBIF answers are cached.
"""
import csv
import json
import time
import urllib.parse
import urllib.request

import duckdb

from common import atlas_parquet, data_dir

SQL = f"""
SELECT split_part(valid_scientific_name,' ',1)||' '||split_part(valid_scientific_name,' ',2) sp, count(*) n,
       any_value(vernacular_fr) nom_fr
FROM read_parquet('{atlas_parquet().as_posix()}')
WHERE class='Aves' AND observed_rank IN ('species','subspecies','form','variety')
  AND valid_scientific_name NOT LIKE '%×%' GROUP BY 1 ORDER BY 2 DESC
"""


def gbif(name, cache):
    if name in cache:
        return cache[name]
    url = "https://api.gbif.org/v1/species/match?" + urllib.parse.urlencode({"name": name, "kingdom": "Animalia", "class": "Aves"})
    req = urllib.request.Request(url, headers={"User-Agent": "mosaic-birds-extraction"})
    cache[name] = json.load(urllib.request.urlopen(req, timeout=60))
    time.sleep(0.35)  # at most 3 requests per second
    return cache[name]


def main():
    d = data_dir()
    cf = d / "gbif_cache.json"
    cache = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else {}
    names = duckdb.sql(SQL).fetchall()
    rows = []
    for sp, n, fr in names:
        r = gbif(sp, cache)
        accepted = r.get("species") if r.get("status") == "SYNONYM" else r.get("canonicalName")
        rows.append(dict(espece_atlas=sp, nom_fr=fr, n_obs=n, gbif_match=r.get("matchType"), gbif_status=r.get("status"),
                         gbif_nom=r.get("canonicalName"), gbif_accepte=accepted, gbif_cle_acceptee=r.get("acceptedUsageKey") or r.get("usageKey")))
    cf.write_text(json.dumps(cache), encoding="utf-8")
    with open(d / "species_name_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    by = {}
    for r in rows:
        by.setdefault(r["gbif_accepte"], []).append(r)
    cand = [(k, v) for k, v in by.items() if k and len(v) > 1]
    with open(d / "name_candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["gbif_accepte", "espece_atlas", "n_obs", "gbif_status"])
        for k, v in cand:
            for r in v:
                w.writerow([k, r["espece_atlas"], r["n_obs"], r["gbif_status"]])
    unmatched = [r["espece_atlas"] for r in rows if r["gbif_match"] in ("NONE", "HIGHERRANK") or r["gbif_status"] != "ACCEPTED"]
    print(len(rows), "names;", len(cand), "GBIF groups with 2+ Atlas names;", len(unmatched), "names not plain ACCEPTED")


if __name__ == "__main__":
    main()
