# /// script
# requires-python = ">=3.10"
# dependencies = ["shapely", "pyproj", "geopandas", "pyarrow", "numpy", "rasterio", "pandas"]
# ///
"""Step 2. Area-weighted regional means of Ouranos CaSRv32 yearly layers.

Layers (collection io, 10 km grid, Lambert azimuthal equal-area):
  CaSRv32_P1_AnnMeanTemp_<year>.tif  annual mean temperature, Kelvin  -> degrees C
  CaSRv32_P12_AnnualPrecip_<year>.tif annual precipitation, mm
Years 1980-2023 exist; 2024 is empty and is left out.

OURANOS_BASE_URL: folder URL holding the yearly files, e.g. https://<endpoint>/<project>:bq-io/ouranos_past_climate_yearly
Files are cached in $MOSAIC_DATA_DIR/ouranos/.

Weighting: each 10 km cell is cut into 10 x 10 sub-cells; a sub-cell counts when its centre is in the
region, so a cell's weight is the share of the region it covers (0 to 1). Cells with no value (NaN,
mostly water) are dropped and the remaining weights renormalised. A region smaller than a sub-cell (1 km)
gets the value of the cell holding its representative point.
Output: climate_region_year.parquet (niveau, region_id, annee, temp_moy, prec_moy) and
climate_region_meta.parquet (share of the region's area with a value, number of cells).
"""
import os
import urllib.request
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
import pyproj
import rasterio
from rasterio.features import rasterize
from rasterio.transform import Affine
from shapely.ops import transform

from common import CLIMATE_YEARS, data_dir

warnings.filterwarnings("ignore", category=DeprecationWarning)
SS = 10  # sub-cells per cell side
VARS = {"temp_moy": "CaSRv32_P1_AnnMeanTemp", "prec_moy": "CaSRv32_P12_AnnualPrecip"}


def get_layer(base, name, year, cache):
    f = cache / f"{name}_{year}.tif"
    if not f.exists():
        urllib.request.urlretrieve(f"{base}/{name}_{year}.tif", f)
    return f


def main():
    base = os.environ.get("OURANOS_BASE_URL")
    if not base:
        raise SystemExit("Set OURANOS_BASE_URL (folder of the yearly Ouranos files).")
    cache = data_dir() / "ouranos"
    cache.mkdir(exist_ok=True)
    regs = gpd.read_parquet(data_dir() / "regions.parquet")
    ref = rasterio.open(get_layer(base, VARS["temp_moy"], 1980, cache))
    crs, tr, W, H = ref.crs, ref.transform, ref.width, ref.height
    proj = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
    # all layers into memory: 44 years x 2 variables x 699 x 766 floats
    stack = {v: np.stack([rasterio.open(get_layer(base, n, y, cache)).read(1) for y in CLIMATE_YEARS]) for v, n in VARS.items()}
    stack["temp_moy"] = stack["temp_moy"] - 273.15  # Kelvin -> degrees C
    valid = np.isfinite(stack["temp_moy"][0]) & np.isfinite(stack["prec_moy"][0])
    print("temperature 1980 Quebec-wide range after conversion:", np.nanmin(stack["temp_moy"][0]), np.nanmax(stack["temp_moy"][0]))
    sub_tr = Affine(tr.a / SS, 0, tr.c, 0, tr.e / SS, tr.f)
    out, meta = [], []
    for r in regs.itertuples():
        g = transform(proj, r.geometry)
        minx, miny, maxx, maxy = g.bounds
        c0 = max(int(np.floor((minx - tr.c) / tr.a)), 0); c1 = min(int(np.ceil((maxx - tr.c) / tr.a)), W)
        r0 = max(int(np.floor((maxy - tr.f) / tr.e)), 0); r1 = min(int(np.ceil((miny - tr.f) / tr.e)), H)
        w = np.zeros((H, W))
        if c1 > c0 and r1 > r0:
            win_tr = sub_tr * Affine.translation(c0 * SS, r0 * SS)
            m = rasterize([(g, 1)], out_shape=((r1 - r0) * SS, (c1 - c0) * SS), transform=win_tr, dtype="uint8")
            cov = m.reshape(r1 - r0, SS, c1 - c0, SS).mean(axis=(1, 3))
            w[r0:r1, c0:c1] = cov
        small = w.sum() == 0
        if small:  # smaller than a 1 km sub-cell: take the cell under a point inside the polygon
            p = transform(proj, r.geometry.representative_point())
            col, row = ~tr * (p.x, p.y)
            w[int(row), int(col)] = 1.0
        wv = np.where(valid, w, 0.0)
        share = wv.sum() / w.sum() if w.sum() else 0.0
        meta.append(dict(niveau=r.niveau, region_id=r.region_id, cellules=int((w > 0).sum()),
                         part_aire_avec_valeur=round(float(share), 3), plus_petite_qu_une_cellule=bool(small)))
        for i, y in enumerate(CLIMATE_YEARS):
            row = dict(niveau=r.niveau, region_id=r.region_id, annee=y)
            for v in VARS:
                a = stack[v][i]
                ok = wv > 0
                ok &= np.isfinite(a)
                row[v] = float((a[ok] * wv[ok]).sum() / wv[ok].sum()) if ok.any() and wv[ok].sum() > 0 else np.nan
            out.append(row)
    pd.DataFrame(out).to_parquet(data_dir() / "climate_region_year.parquet", index=False)
    mt = pd.DataFrame(meta)
    mt.to_parquet(data_dir() / "climate_region_meta.parquet", index=False)
    print(mt.groupby("niveau").agg(regions=("region_id", "size"), sans_valeur=("part_aire_avec_valeur", lambda s: int((s == 0).sum())),
                                   petites=("plus_petite_qu_une_cellule", "sum"), part_min=("part_aire_avec_valeur", "min")))


if __name__ == "__main__":
    main()
