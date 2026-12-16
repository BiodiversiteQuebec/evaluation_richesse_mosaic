# /// script
# requires-python = ">=3.10"
# dependencies = ["shapely", "pyproj", "geopandas", "pyarrow", "numpy"]
# ///
"""Step 1. Region polygons -> regions.parquet (GeoParquet, WGS84, simplified) with equal-area centroids.

Raw polygons come from the Atlas API (view web_regions). They are cached in
$MOSAIC_DATA_DIR/raw_regions/<level>.json; download needs ATLAS_API_TOKEN (and ATLAS_API_URL).
Each file is a JSON list of {fid, name_fr, tag_fr, geom (GeoJSON, WGS84)}.
"""
import json
import warnings
import os
import urllib.request

import geopandas as gpd
import pyproj
from shapely.geometry import shape
from shapely.ops import transform

warnings.filterwarnings("ignore", category=DeprecationWarning)
from common import AREA_CRS, CELL_LEVEL, LEVELS, SIMPLIFY_DEG, data_dir

API = os.environ.get("ATLAS_API_URL", "https://staging.biodiversite-quebec.ca/api/v4")


def fetch(level, path):
    typ, scale = level.rsplit("_", 1)
    tok = os.environ.get("ATLAS_API_TOKEN")
    if not tok:
        raise SystemExit(f"{path} missing and ATLAS_API_TOKEN not set.")
    url = f"{API}/web_regions?type=eq.{typ}&scale=eq.{scale}&select=fid,name_fr,tag_fr,geom&limit=20000"
    req = urllib.request.Request(url, headers={"Accept-Profile": "atlas_api", "Authorization": "Bearer " + tok})
    data = json.load(urllib.request.urlopen(req, timeout=900))
    path.write_text(json.dumps(data), encoding="utf-8")


def main():
    raw = data_dir() / "raw_regions"
    raw.mkdir(exist_ok=True)
    for lv in LEVELS + [CELL_LEVEL]:
        if not (raw / f"{lv}.json").exists() and not (raw / f"reg_{lv}.json").exists():
            fetch(lv, raw / f"{lv}.json")
    to_m = pyproj.Transformer.from_crs("EPSG:4326", AREA_CRS, always_xy=True).transform
    to_deg = pyproj.Transformer.from_crs(AREA_CRS, "EPSG:4326", always_xy=True).transform
    rows = []
    for lv in LEVELS:
        f = raw / f"{lv}.json"
        if not f.exists():
            f = raw / f"reg_{lv}.json"
        for r in json.loads(f.read_text(encoding="utf-8")):
            g = shape(r["geom"]).simplify(SIMPLIFY_DEG, preserve_topology=True)
            c = transform(to_deg, transform(to_m, g).centroid)   # centroid computed in an equal-area projection
            rows.append(dict(niveau=lv, niveau_nom=r["tag_fr"], region_id=int(r["fid"]), region_nom=r["name_fr"],
                             lat=round(c.y, 5), long=round(c.x, 5),
                             centroide_hors_polygone=not g.contains(c),
                             aire_km2=round(transform(to_m, g).area / 1e6, 1), geometry=g))
    gdf = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    gdf.to_parquet(data_dir() / "regions.parquet", index=False)
    print(gdf.groupby("niveau").agg(n=("region_id", "size"), centroid_outside=("centroide_hors_polygone", "sum")))


if __name__ == "__main__":
    main()
