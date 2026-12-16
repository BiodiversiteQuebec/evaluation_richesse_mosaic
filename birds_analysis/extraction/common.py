"""Shared settings for the birds extraction. Paths come from environment variables.

MOSAIC_DATA_DIR   working folder for inputs and outputs (never inside the repository)
ATLAS_PARQUET     the complete Atlas export (atlas_YYYY-MM-DD.parquet); default: newest in ATLAS_DIR
ATLAS_DIR         folder holding Atlas exports (default ~/data/atlas)
ATLAS_API_TOKEN   only to download region polygons (script 01), if not already cached
"""
import os
import re
from pathlib import Path

LEVELS = ["cadre_eco_1", "cadre_eco_2", "cadre_eco_3",
          "dom_bio_1", "dom_bio_2", "dom_bio_3", "dom_bio_4", "dom_bio_5"]
CELL_LEVEL = "hex_20"            # Atlas hexagon level used for the "cells" sample (median area 123 km2, NOT 20 km wide)
YEAR_MIN, YEAR_MAX = 1980, 2024  # study period
CLIMATE_YEARS = range(1980, 2024)  # Ouranos yearly layers exist up to 2023 (2024 is empty)
SIMPLIFY_DEG = 0.001             # polygon simplification (about 100 m), used for BOTH assignment and output
# Equal-area projection used for centroids (Quebec-centred Albers)
AREA_CRS = "+proj=aea +lat_1=46 +lat_2=60 +lat_0=52 +lon_0=-68 +datum=WGS84 +units=m"

def data_dir() -> Path:
    p = os.environ.get("MOSAIC_DATA_DIR")
    if not p:
        raise SystemExit("Set MOSAIC_DATA_DIR to the working folder (outside the repository).")
    d = Path(p).expanduser()
    d.mkdir(parents=True, exist_ok=True)
    return d

def atlas_parquet() -> Path:
    p = os.environ.get("ATLAS_PARQUET")
    if p:
        return Path(p).expanduser()
    d = Path(os.environ.get("ATLAS_DIR", "~/data/atlas")).expanduser()
    files = sorted(f for f in d.glob("atlas_*.parquet") if re.fullmatch(r"atlas_\d{4}-\d{2}-\d{2}\.parquet", f.name))
    if not files:
        raise SystemExit(f"No atlas_YYYY-MM-DD.parquet in {d}. Set ATLAS_PARQUET.")
    return files[-1]
