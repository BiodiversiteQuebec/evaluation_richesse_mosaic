# /// script
# requires-python = ">=3.10"
# dependencies = ["duckdb", "shapely", "geopandas", "pyarrow", "numpy", "pandas"]
# ///
"""Step 4. Build birds_region_year_species.parquet (one row per level x region x year x species).

Needs steps 1 and 2 done (regions.parquet, climate_region_year.parquet) and name_merges.csv (next to this script).

Definitions
  visite   = same place (exact longitude/latitude) + same date (year, month, day); all observers and datasets merged.
             A species is present in a visit when at least one kept record of it exists there.
  cellule  = Atlas hexagon of level hex_20 (median area 123 km2 in an equal-area projection, about 12 km flat to flat; the "20" is only the Atlas level name). Cells counted in a region-year = hexagons holding at least one
             kept record located in that region in that year.
  *_total  = counted over all species (same value on every row of a region-year).
Filters (counts of each step are written to filter_log.csv)
  class Aves; rank species or lower, reduced to two words (genus species); hybrids ("x") out;
  years 1980-2024 with a full date (month and day); no true absence (observation_value = 0);
  datasets with a single species out (list in datasets_une_espece_exclus.csv);
  duplicate-flagged records kept (presence by visit removes the effect of copies).
Output has no observation coordinate and no observer name.
"""
import csv
import json
import warnings
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely import STRtree
from shapely.geometry import shape

from common import CELL_LEVEL, LEVELS, YEAR_MAX, YEAR_MIN, atlas_parquet, data_dir

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent


def main():
    d = data_dir()
    pq = atlas_parquet().as_posix()
    (d / "build.duckdb").unlink(missing_ok=True)   # always start from an empty working database
    con = duckdb.connect(str(d / "build.duckdb"))
    con.execute("PRAGMA memory_limit='12GB'")
    q = lambda s: con.execute(s).fetchall()
    log = []

    def step(name, sql):
        n = q(sql)[0][0]
        log.append((name, n)); print(f"{name}: {n:,}", flush=True)

    # 0. raw birds, with a two-word species name
    con.execute(f"""CREATE OR REPLACE TABLE raw AS
      SELECT dataset_name ds, valid_scientific_name sp, observed_rank rk, year_obs yr, month_obs mo, day_obs dy,
             observation_value oval, longitude lon, latitude lat, vernacular_fr vfr,
             list_contains(code_flags,'TAXON_SENSITIVE') sens,
             CASE WHEN observed_rank IN ('species','subspecies','form','variety') AND valid_scientific_name NOT LIKE '%×%'
                       AND valid_scientific_name NOT LIKE '% x %'
                  THEN split_part(valid_scientific_name,' ',1)||' '||split_part(valid_scientific_name,' ',2) END spv
      FROM read_parquet('{pq}') WHERE class='Aves'""")
    step("1 oiseaux (classe Aves)", "select count(*) from raw")
    step("2 rang espece ou inferieur, sans hybride", "select count(*) from raw where spv is not null")
    # datasets with one species only (computed on rows with a species-level name)
    one = q("select ds, count(*) from raw where spv is not null group by ds having count(distinct spv)=1 order by 2 desc")
    with open(d / "datasets_une_espece_exclus.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["jeu_de_donnees", "n_observations"]); w.writerows(one)
    con.execute("CREATE OR REPLACE TABLE one_sp(ds varchar)")
    con.executemany("insert into one_sp values (?)", [(r[0],) for r in one])
    con.execute("""CREATE OR REPLACE TABLE k AS SELECT * FROM raw WHERE spv IS NOT NULL AND ds NOT IN (SELECT ds FROM one_sp)""")
    step(f"3 sans les {len(one)} jeux a une seule espece", "select count(*) from k")
    con.execute(f"CREATE OR REPLACE TABLE k2 AS SELECT * FROM k WHERE yr BETWEEN {YEAR_MIN} AND {YEAR_MAX} AND lon IS NOT NULL")
    step(f"4 annees {YEAR_MIN}-{YEAR_MAX}", "select count(*) from k2")
    con.execute("CREATE OR REPLACE TABLE k3 AS SELECT * FROM k2 WHERE mo IS NOT NULL AND dy IS NOT NULL")
    step("5 date complete (mois et jour)", "select count(*) from k3")
    con.execute("CREATE OR REPLACE TABLE k4 AS SELECT * FROM k3 WHERE oval <> 0")
    step("6 sans vraie absence (observation_value = 0)", "select count(*) from k4")
    # name merges
    merges = pd.read_csv(HERE / "name_merges.csv")
    con.execute("CREATE OR REPLACE TABLE merges(nom_origine varchar, nom_retenu varchar)")
    con.executemany("insert into merges values (?,?)", list(zip(merges.nom_origine, merges.nom_retenu)))
    con.execute("""CREATE OR REPLACE TABLE k5pre AS SELECT k4.*, coalesce(m.nom_retenu, k4.spv) esp FROM k4 LEFT JOIN merges m ON m.nom_origine=k4.spv""")
    step("7 apres fusion des noms doubles (lignes touchees)", "select count(*) from k5pre where esp<>spv")
    step("  especes distinctes avant le filtre LFVQ", "select count(distinct esp) from k5pre")

    # LFVQ filter (list = lfvq_birds.csv from step 5). A species is kept when its name (after merge), its original
    # name, a name merged with it, or a former name listed by the LFVQ is a LFVQ name. Matching on two-word names.
    lf = pd.read_csv(d / "lfvq_birds.csv", encoding="utf-8")
    two = lambda x: " ".join(str(x).split()[:2])
    allowed = {two(v) for c in ("nom_scientifique", "ancien_nom") for v in lf[c].dropna() if str(v).strip()}
    for a_, b_ in zip(merges.nom_origine, merges.nom_retenu):  # a merged group is kept if any of its names is listed
        if a_ in allowed or b_ in allowed:
            allowed |= {a_, b_}
    con.execute("CREATE OR REPLACE TABLE allowed(nom varchar)")
    con.executemany("insert into allowed values (?)", [(a,) for a in sorted(allowed)])
    con.execute("CREATE OR REPLACE TABLE k5 AS SELECT * FROM k5pre WHERE esp IN (SELECT nom FROM allowed) OR spv IN (SELECT nom FROM allowed)")
    step("8 apres filtre LFVQ (noms et anciens noms)", "select count(*) from k5")
    step("  especes distinctes apres le filtre LFVQ", "select count(distinct esp) from k5")
    ex = con.execute("""SELECT esp espece, mode(vfr) FILTER (WHERE vfr IS NOT NULL) nom_fr,
          count(distinct (lon, lat, yr, mo, dy)) FILTER (WHERE yr BETWEEN 2000 AND 2023) visites_2000_2023, count(*) n_obs,
          'absente de la LFVQ (aucun nom ni ancien nom apparie)' raison
        FROM k5pre WHERE NOT (esp IN (SELECT nom FROM allowed) OR spv IN (SELECT nom FROM allowed))
        GROUP BY esp ORDER BY 3 DESC""").df()
    lfr = {x.strip().lower() for x in lf.nom_francais.dropna()}
    ex["nom_fr_dans_lfvq"] = ex.nom_fr.fillna("").str.strip().str.lower().isin(lfr)
    ex.loc[ex.nom_fr_dans_lfvq, "raison"] = "appariement douteux : absente par le nom scientifique, mais son nom francais est dans la LFVQ"
    ex.to_csv(d / "especes_exclues_lfvq.csv", index=False, encoding="utf-8")
    print("excluded species:", len(ex), "| with more than 10 visits 2000-2023:", int((ex.visites_2000_2023 > 10).sum()))
    print(ex[ex.visites_2000_2023 > 10][["espece", "visites_2000_2023"]].to_string(index=False))

    # 1. distinct points -> regions and cells
    con.execute("CREATE OR REPLACE TABLE pts AS SELECT * , row_number() over () pid FROM (SELECT DISTINCT lon, lat FROM k5)")
    pts = con.execute("select pid, lon, lat from pts order by pid").fetchnumpy()   # numpy dict; the table of the same name stays in SQL only
    P = shapely.points(pts["lon"], pts["lat"])
    regs = gpd.read_parquet(d / "regions.parquet")
    assign = []  # (niveau, pid, fid)
    for lv in LEVELS:
        g = regs[regs.niveau == lv]
        pi, gi = STRtree(list(g.geometry)).query(P, predicate="within")
        o = np.lexsort((gi, pi)); pi, gi = pi[o], gi[o]   # a point in two overlapping polygons goes to the first one (deterministic)
        _, first = np.unique(pi, return_index=True)
        assign.append(pd.DataFrame(dict(niveau=lv, pid=pts["pid"][pi[first]], fid=g.region_id.values[gi[first]])))
    hexf = d / "raw_regions" / f"{CELL_LEVEL}.json"
    if not hexf.exists():
        hexf = d / "raw_regions" / f"reg_{CELL_LEVEL}.json"
    hx = json.loads(hexf.read_text(encoding="utf-8"))
    pi, gi = STRtree([shape(h["geom"]) for h in hx]).query(P, predicate="within")
    o = np.lexsort((gi, pi)); pi, gi = pi[o], gi[o]
    _, first = np.unique(pi, return_index=True)
    cell_df = pd.DataFrame(dict(pid=pts["pid"][pi[first]], cell=np.array([h["fid"] for h in hx])[gi[first]]))
    ptreg_df = pd.concat(assign)   # not named like the table: DuckDB would read an older table first
    con.execute("CREATE OR REPLACE TABLE ptreg AS SELECT * FROM ptreg_df")
    con.execute("CREATE OR REPLACE TABLE ptcell AS SELECT * FROM cell_df")

    # 2. visits and species-in-visit
    con.execute("""CREATE OR REPLACE TABLE vs AS
      SELECT p.pid, k5.yr, k5.mo, k5.dy, k5.esp, count(*) n
      FROM k5 JOIN pts p ON p.lon=k5.lon AND p.lat=k5.lat GROUP BY ALL""")
    con.execute("CREATE OR REPLACE TABLE vs2 AS SELECT dense_rank() OVER (ORDER BY pid,yr,mo,dy) vid, * FROM vs")
    step("9 visites distinctes (lieu + date)", "select count(distinct vid) from vs2")
    step("  paires visite-espece", "select count(*) from vs2")

    # 3. aggregates per level
    parts = []
    nors = []
    for lv in LEVELS:
        con.execute(f"""CREATE OR REPLACE TABLE x AS
          SELECT r.fid, v.yr, v.esp, v.vid, v.n, c.cell
          FROM vs2 v JOIN ptreg r ON r.pid=v.pid AND r.niveau='{lv}' LEFT JOIN ptcell c ON c.pid=v.pid""")
        con.execute("""CREATE OR REPLACE TABLE tot AS
          SELECT fid, yr, count(distinct vid) visites_total, count(distinct cell) cellules_total FROM x GROUP BY ALL""")
        con.execute("""CREATE OR REPLACE TABLE spp AS
          SELECT fid, yr, esp, count(distinct vid) visites_espece, count(distinct cell) cellules_espece, sum(n) n_obs FROM x GROUP BY ALL""")
        df = con.execute(f"SELECT '{lv}' niveau, s.fid region_id, s.yr annee, s.esp espece, s.visites_espece, t.visites_total, s.cellules_espece, t.cellules_total, s.n_obs FROM spp s JOIN tot t USING (fid, yr)").df()
        parts.append(df)
        inreg = q("select coalesce(sum(n),0) from x")[0][0]
        allobs = q("select sum(n) from vs2")[0][0]
        nors.append((lv, int(allobs), int(inreg), round(1 - inreg / allobs, 5)))
        print(lv, len(df), "rows", flush=True)
    out = pd.concat(parts, ignore_index=True)
    with open(d / "obs_sans_region.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["niveau", "n_obs_gardees", "n_obs_dans_une_region", "part_sans_region"]); w.writerows(nors)

    # 4. attributes
    regcol = regs.drop(columns="geometry")[["niveau", "niveau_nom", "region_id", "region_nom", "lat", "long"]]
    clim = pd.read_parquet(d / "climate_region_year.parquet")
    sp = con.execute("""SELECT esp espece, any_value(sens) FILTER (WHERE true) _s, max(sens::int)::boolean sensible,
         mode(vfr) FILTER (WHERE rk='species' AND vfr IS NOT NULL) nom_fr FROM k5 GROUP BY esp""").df().drop(columns="_s")
    out = out.merge(regcol, on=["niveau", "region_id"], how="left").merge(clim, on=["niveau", "region_id", "annee"], how="left").merge(sp, on="espece", how="left")
    cols = ["niveau", "niveau_nom", "region_id", "region_nom", "annee", "espece", "nom_fr", "visites_espece", "visites_total",
            "cellules_espece", "cellules_total", "n_obs", "lat", "long", "temp_moy", "prec_moy", "sensible"]
    out = out[cols].sort_values(["niveau", "region_id", "annee", "espece"]).reset_index(drop=True)
    for c in ("visites_espece", "visites_total", "cellules_espece", "cellules_total", "n_obs", "annee", "region_id"):
        out[c] = out[c].astype("int64")
    out["temp_moy"] = out.temp_moy.round(3); out["prec_moy"] = out.prec_moy.round(1)
    out.to_parquet(d / "birds_region_year_species.parquet", index=False, compression="zstd")

    ra = (out.groupby(["niveau", "region_id", "annee"]).agg(region_nom=("region_nom", "first"), visites_total=("visites_total", "first"),
          cellules_total=("cellules_total", "first"), temp_moy=("temp_moy", "first"), prec_moy=("prec_moy", "first"),
          nb_especes=("espece", "size")).reset_index())
    ra["echantillon"] = 1  # sampling unit = region x year with at least one kept observation
    ra["n_annees_region"] = ra.groupby(["niveau", "region_id"])["annee"].transform("size")  # years with data of the region
    ra.to_csv(d / "regions_annees.csv", index=False, encoding="utf-8")
    with open(d / "filter_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["etape", "n"]); w.writerows(log)
    print("rows", len(out), "region-years", len(ra))


if __name__ == "__main__":
    main()
