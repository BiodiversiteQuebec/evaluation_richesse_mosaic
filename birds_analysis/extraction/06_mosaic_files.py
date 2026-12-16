# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "pyarrow", "numpy"]
# ///
"""Step 6. MOSAIC-format files (same roles as Y and Xgroup in fungi_analysis/fitFungi.R).

For each level in LEVELS_OUT and the years YEARS:
  Y_<level>_<y0>_<y1>.parquet       sampling units (region x year with at least one kept observation) in rows,
                                    sorted by region_id then year; species in columns; 0/1 presence.
                                    First column `rowname` = "<region_id>_<year>"; species without any presence are dropped.
  Xgroup_<level>_<y0>_<y1>.parquet  one row per region, same order as in Y: site (1..K), region_id, lon, lat,
                                    temp_mean, prec_mean (means over the region's sampled years), n (= number of rows of Y for the region).
In R:  Y <- arrow::read_parquet("Y_...parquet"); rn <- Y$rowname; Y <- as.matrix(Y[,-1]); rownames(Y) <- rn
"""
import numpy as np
import pandas as pd

from common import data_dir

LEVELS_OUT = ["cadre_eco_1", "cadre_eco_2"]
Y0, Y1 = 2000, 2023


def main():
    d = data_dir()
    df = pd.read_parquet(d / "birds_region_year_species.parquet")
    df = df[(df.annee >= Y0) & (df.annee <= Y1)]
    for lv in LEVELS_OUT:
        x = df[df.niveau == lv]
        ru = x[["region_id", "annee"]].drop_duplicates().sort_values(["region_id", "annee"]).reset_index(drop=True)
        ru["rowname"] = ru.region_id.astype(str) + "_" + ru.annee.astype(str)
        species = sorted(x.espece.unique())
        ri = pd.Series(np.arange(len(ru)), index=pd.MultiIndex.from_frame(ru[["region_id", "annee"]]))
        rows = ri.loc[pd.MultiIndex.from_frame(x[["region_id", "annee"]])].values
        cols = pd.Series(np.arange(len(species)), index=species).loc[x.espece].values
        Y = np.zeros((len(ru), len(species)), dtype=np.int8)
        Y[rows, cols] = 1
        keep = Y.sum(axis=0) > 0
        Yd = pd.DataFrame(Y[:, keep], columns=np.array(species)[keep])
        Yd.insert(0, "rowname", ru.rowname.values)
        Yd.to_parquet(d / f"Y_{lv}_{Y0}_{Y1}.parquet", index=False)
        g = x.groupby("region_id").agg(lon=("long", "first"), lat=("lat", "first"), temp_mean=("temp_moy", "mean"),
                                       prec_mean=("prec_moy", "mean")).reset_index()
        n = ru.groupby("region_id").size().rename("n").reset_index()
        xg = g.merge(n, on="region_id").sort_values("region_id").reset_index(drop=True)
        xg.insert(0, "site", np.arange(1, len(xg) + 1))
        xg.to_parquet(d / f"Xgroup_{lv}_{Y0}_{Y1}.parquet", index=False)
        # checks
        assert xg.n.sum() == len(Yd), "sum(n) != rows of Y"
        assert (ru.region_id.values == np.repeat(xg.region_id.values, xg.n.values)).all(), "row order differs from Xgroup"
        assert (Yd.drop(columns="rowname").sum(axis=0) > 0).all()
        print(f"{lv}: Y {Yd.shape[0]} x {Yd.shape[1]-1}, regions {len(xg)}, sum(n)={xg.n.sum()}, "
              f"species dropped {int((~keep).sum())}, mean prevalence {Y[:, keep].mean():.3f}")


if __name__ == "__main__":
    main()
