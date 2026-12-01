"""Clip the public rasters the tasks use: 3DEP 1/3 arc-second DEM, Sentinel-2 L2A, NLCD 2001/2021.

Run: pixi run --manifest-path env/pixi.toml python fetch_rasters.py [outdir]
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import json
import pathlib
import sys
import urllib.request

from osgeo import gdal

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else str(P.DATA / "rasters"))

DEM_URL = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/n41w112/USGS_13_n41w112.tif"
DEM_WIN = [-112.00, 40.83, -111.45, 40.42]  # ulx, uly, lrx, lry in NAD83 degrees

# Collection 1: raw DN still carry the +1000 BOA offset, and the STAC item says so. The older
# sentinel-2-l2a COGs have the offset removed while their STAC metadata still lists it.
S2_ITEM = "S2C_T12TVL_20260730T181809_L2A"
S2_BASE = f"https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com/sentinel-2-c1-l2a/12/T/VL/2026/7/{S2_ITEM}"
S2_STAC = f"https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a/items/{S2_ITEM}"
S2_WIN = [420000, 4512000, 440000, 4494000]  # EPSG:32612

NLCD_WCS = "https://www.mrlc.gov/geoserver/mrlc_download/wcs"
NLCD_BOX = (-1362465, 2038455, -1292205, 2107215)  # EPSG:5070, snapped to the 30 m grid


def nlcd(year, path):
    xmin, ymin, xmax, ymax = NLCD_BOX
    url = (
        f"{NLCD_WCS}?service=WCS&version=2.0.1&request=GetCoverage"
        f"&coverageId=mrlc_download__NLCD_{year}_Land_Cover_L48&format=image/tiff"
        f"&subset=X({xmin},{xmax})&subset=Y({ymin},{ymax})"
    )
    tmp = path.with_suffix(".wcs.tif")
    urllib.request.urlretrieve(url, tmp)
    gdal.Translate(str(path), str(tmp), creationOptions=["COMPRESS=DEFLATE"])
    tmp.unlink()
    return url


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    log = {}
    gdal.Translate(
        str(OUT / "dem_3dep13_n41w112_clip.tif"),
        "/vsicurl/" + DEM_URL,
        projWin=DEM_WIN,
        creationOptions=["COMPRESS=DEFLATE", "PREDICTOR=3", "TILED=YES"],
    )
    log["dem"] = {"source": DEM_URL, "projWin_nad83": DEM_WIN}
    for band in ["B04", "B08", "SCL"]:
        gdal.Translate(
            str(OUT / f"s2_{band}.tif"),
            f"/vsicurl/{S2_BASE}/{band}.tif",
            projWin=S2_WIN,
            creationOptions=["COMPRESS=DEFLATE", "TILED=YES"],
        )
    urllib.request.urlretrieve(S2_STAC, OUT / "s2_item.json")
    log["sentinel2"] = {"item": S2_ITEM, "base": S2_BASE, "projWin_32612": S2_WIN}
    log["nlcd"] = {y: nlcd(y, OUT / f"nlcd_{y}_land_cover.tif") for y in (2001, 2021)}
    (OUT / "rasters.json").write_text(json.dumps(log, indent=2))
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
