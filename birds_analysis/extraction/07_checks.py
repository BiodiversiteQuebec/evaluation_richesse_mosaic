# /// script
# requires-python = ">=3.10"
# dependencies = ["duckdb", "shapely", "geopandas", "pyarrow", "numpy", "pandas"]
# ///
"""Step 7. Checks on the outputs, including an independent recount from the raw Atlas parquet.

The recount re-applies the filters with pandas/shapely on the raw rows of three region-years (no use of
build.duckdb or of the point-to-region tables of step 4).
"""
import json
import warnings
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

from common import CELL_LEVEL, atlas_parquet, data_dir

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent


def main():
    d = data_dir()
    df = pd.read_parquet(d / "birds_region_year_species.parquet")
    key = ["niveau", "region_id", "annee", "espece"]
    print("rows", len(df), "| unique key:", not df.duplicated(key).any())
    print("visites_espece <= visites_total:", bool((df.visites_espece <= df.visites_total).all()),
          "| cellules_espece <= cellules_total:", bool((df.cellules_espece <= df.cellules_total).all()))
    g = df.groupby(["niveau", "region_id", "annee"])
    print("totals constant per region-year:", bool((g.visites_total.nunique() == 1).all() and (g.cellules_total.nunique() == 1).all()))
    print("species / regions / region-years per level:")
    print(df.groupby("niveau").agg(especes=("espece", "nunique"), regions=("region_id", "nunique"), lignes=("espece", "size")).to_string())
    print(g.size().groupby("niveau").size().rename("region_annees").to_string())
    print("columns:", list(df.columns), "| any observer/observation coordinate column:", any(c in df.columns for c in ("record_by", "longitude", "latitude", "geom")))
    print("one centroid per region:", bool((df.groupby(["niveau", "region_id"])[["lat", "long"]].nunique() == 1).all().all()))
    t = df.drop_duplicates(["niveau", "region_id", "annee"])
    t = t[t.niveau == "cadre_eco_2"]
    print("temp_moy C range", round(t.temp_moy.min(), 1), round(t.temp_moy.max(), 1), "| prec_moy mm range", round(t.prec_moy.min()), round(t.prec_moy.max()),
          "| corr(temp, lat) =", round(float(np.corrcoef(t.dropna().lat, t.dropna().temp_moy)[0, 1]), 3), "| rows with null climate (2024):", int(df.temp_moy.isna().sum()))
    south = t[t.lat < 47].temp_moy.mean(); north = t[t.lat > 55].temp_moy.mean()
    print(f"mean temp south (<47N) {south:.1f} C vs north (>55N) {north:.1f} C")
    print("share of observations without region:", pd.read_csv(d / "obs_sans_region.csv").to_string(index=False))
    for f in sorted(d.glob("*.parquet")) + [d / "regions_annees.csv"]:
        if f.name.startswith(("birds", "regions", "Y_", "Xgroup")):
            print(f"{f.name}: {f.stat().st_size/1e6:.1f} MB")

    # reference recount made from the raw export BEFORE any filter (small gaps are expected: our filters remove a few rows)
    ref = {  # region name -> (visits, cells, visits with Poecile atricapillus), year 2020, level cadre_eco_1
        "Basses-terres du Saint-Laurent": (118804, 251, 58814), "Les Appalaches": (46446, 417, 23941),
        "Les Laurentides méridionales": (27694, 462, 14927), "Bassin de la baie d'Ungava": (45, 5, 0), "Péninsule d'Ungava": (6, 3, 0)}
    x20 = df[(df.niveau == "cadre_eco_1") & (df.annee == 2020)]
    for name, (ev, ec, ep) in ref.items():
        r = x20[x20.region_nom == name]
        if r.empty:
            print(f"reference 2020 {name}: region-year missing from output -> FAIL"); continue
        v, c = int(r.visites_total.iloc[0]), int(r.cellules_total.iloc[0])
        p = r[r.espece == "Poecile atricapillus"]
        pv = int(p.visites_espece.iloc[0]) if len(p) else 0
        # visits: our filters (single-species datasets, no full date, species outside the LFVQ) remove up to ~7% of visits
        ok = (ev * 0.93 - 2 <= v <= ev + 2) and abs(c - ec) <= max(2, 0.02 * ec) and abs(pv - ep) <= max(2, 0.02 * ep)
        print(f"reference 2020 {name}: visits {v} (ref {ev}), cells {c} (ref {ec}), Poecile atricapillus visits {pv} (ref {ep}) -> {'ok' if ok else 'FAIL'}")
    assert x20[x20.region_nom == "Péninsule d'Ungava"].espece.eq("Poecile atricapillus").sum() == 0, "mesange presente dans la peninsule d'Ungava"
    # thin region-years 2000-2023
    ra = df[df.annee.between(2000, 2023)].drop_duplicates(["niveau", "region_id", "annee"])
    for lv in ("cadre_eco_1", "cadre_eco_2"):
        y = ra[ra.niveau == lv]
        print(f"{lv} 2000-2023: {len(y)} region-years; < 10 visits: {int((y.visites_total < 10).sum())}; < 30 visits: {int((y.visites_total < 30).sum())}")

    # independent recount
    regs = gpd.read_parquet(d / "regions.parquet")
    hx = json.loads(next((d / "raw_regions").glob(f"*{CELL_LEVEL}.json")).read_text(encoding="utf-8"))
    hexg = [shape(h["geom"]) for h in hx]; hexid = np.array([h["fid"] for h in hx])
    merges = pd.read_csv(HERE / "name_merges.csv"); mp = dict(zip(merges.nom_origine, merges.nom_retenu))
    one = set(pd.read_csv(d / "datasets_une_espece_exclus.csv").jeu_de_donnees)
    lf = d / "lfvq_birds.csv"
    allowed = None
    if lf.exists():
        l = pd.read_csv(lf)
        allowed = {" ".join(str(v).split()[:2]) for c in ("nom_scientifique", "ancien_nom") for v in l[c].dropna() if str(v).strip()}
        for a_, b_ in zip(merges.nom_origine, merges.nom_retenu):
            if a_ in allowed or b_ in allowed:
                allowed |= {a_, b_}
    rng = np.random.default_rng(1)
    picks = []
    for lv in ("cadre_eco_2", "cadre_eco_1", "dom_bio_5"):
        ra = df[df.niveau == lv].drop_duplicates(["region_id", "annee"])
        ra = ra[(ra.visites_total >= 20) & (ra.annee.between(2005, 2022))]
        r = ra.iloc[int(rng.integers(len(ra)))]
        picks.append((lv, int(r.region_id), int(r.annee)))
    pq = atlas_parquet().as_posix()
    for lv, rid, yr in picks:
        geom = regs[(regs.niveau == lv) & (regs.region_id == rid)].geometry.iloc[0]
        minx, miny, maxx, maxy = geom.bounds
        raw = duckdb.sql(f"""SELECT valid_scientific_name sp, observed_rank rk, dataset_name ds, month_obs mo, day_obs dy, observation_value v,
              longitude lon, latitude lat FROM read_parquet('{pq}')
              WHERE class='Aves' AND year_obs={yr} AND longitude BETWEEN {minx} AND {maxx} AND latitude BETWEEN {miny} AND {maxy}""").df()
        raw = raw[raw.rk.isin(["species", "subspecies", "form", "variety"]) & ~raw.sp.str.contains("×| x ", regex=True)]
        raw = raw[~raw.ds.isin(one) & raw.mo.notna() & raw.dy.notna() & (raw.v != 0)]
        raw["esp"] = raw.sp.str.split().str[:2].str.join(" ").map(lambda s: mp.get(s, s))
        if allowed is not None:
            orig = raw.sp.str.split().str[:2].str.join(" ")
            raw = raw[raw.esp.isin(allowed) | orig.isin(allowed)]
        pts = shapely.points(raw.lon.values, raw.lat.values)
        raw = raw[shapely.within(pts, geom)]
        raw["vid"] = raw.lon.astype(str) + "|" + raw.lat.astype(str) + "|" + raw.mo.astype(int).astype(str) + "|" + raw.dy.astype(int).astype(str)
        tree = shapely.STRtree(hexg)
        pp = shapely.points(raw.lon.values, raw.lat.values)
        pi, gi = tree.query(pp, predicate="within")
        cell = pd.Series(-1, index=range(len(raw))); cell.iloc[pi[::-1]] = hexid[gi[::-1]]
        raw["cell"] = cell.values
        exp = df[(df.niveau == lv) & (df.region_id == rid) & (df.annee == yr)]
        vt, ct, ns = raw.vid.nunique(), raw[raw.cell >= 0].cell.nunique(), raw.esp.nunique()
        sp3 = exp.sort_values("visites_espece", ascending=False).espece.iloc[[0, len(exp)//2, -1]]
        ok_sp = all(raw[raw.esp == s].vid.nunique() == int(exp[exp.espece == s].visites_espece.iloc[0]) and
                    len(raw[raw.esp == s]) == int(exp[exp.espece == s].n_obs.iloc[0]) for s in sp3)
        print(f"recount {lv} region {rid} year {yr}: visites_total {vt} vs {int(exp.visites_total.iloc[0])}; cellules_total {ct} vs {int(exp.cellules_total.iloc[0])}; "
              f"species {ns} vs {len(exp)}; 3 species visits/n_obs match: {ok_sp}")


if __name__ == "__main__":
    main()
