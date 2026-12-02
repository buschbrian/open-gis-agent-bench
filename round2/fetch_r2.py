"""Fetch round 2 inputs: Forsyth Fire perimeter (NIFC WFIGS) and Sentinel-2 C1 clips around it.

Run: pixi run --manifest-path $GISBENCH_HOME/env/pixi.toml python fetch_r2.py
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import json
import pathlib
import urllib.parse
import urllib.request

import geopandas as gpd
from osgeo import gdal

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")

OUT = P.DATA / "round2"
WFIGS = ("https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/"
         "WFIGS_Interagency_Perimeters/FeatureServer/0/query")
STAC = "https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a/items/"
BASE = "https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com/sentinel-2-c1-l2a/12/S/TG/2025"
SCENES = {
    "pre_20250618": ("6", "S2C_T12STG_20250618T182701_L2A"),
    "post_20250819": ("8", "S2A_T12STG_20250819T182837_L2A"),
    "post_20250916": ("9", "S2C_T12STG_20250916T183035_L2A"),
}
BANDS = ["B08", "B8A", "B12", "SCL"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    q = urllib.parse.urlencode({"where": "OBJECTID=49408", "outFields": "*", "outSR": "4326", "f": "geojson"})
    urllib.request.urlretrieve(f"{WFIGS}?{q}", OUT / "forsyth_perimeter_wfigs.geojson")
    per = gpd.read_file(OUT / "forsyth_perimeter_wfigs.geojson").to_crs(32612)
    x0, y0, x1, y1 = per.total_bounds
    pad = 1500
    win = [x0 - pad, y1 + pad, x1 + pad, y0 - pad]
    win = [round(v / 20) * 20 for v in win]
    log = {"perimeter": "WFIGS_Interagency_Perimeters OBJECTID 49408 (Forsyth, final)", "projWin_32612": win,
           "scenes": {}}
    for key, (month, item) in SCENES.items():
        for b in BANDS:
            gdal.Translate(str(OUT / f"{key}_{b}.tif"), f"/vsicurl/{BASE}/{month}/{item}/{b}.tif", projWin=win,
                           creationOptions=["COMPRESS=DEFLATE", "TILED=YES"])
        urllib.request.urlretrieve(STAC + item, OUT / f"{key}_{item}.json")
        log["scenes"][key] = item
    (OUT / "round2_sources.json").write_text(json.dumps(log, indent=2))
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
