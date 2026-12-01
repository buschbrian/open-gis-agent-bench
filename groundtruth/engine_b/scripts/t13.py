import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import numpy as np, csv, os, subprocess
from osgeo import gdal
gdal.UseExceptions()
B = str(P.TASKS / "13" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "13") + "/forest_to_developed.csv"
S = str(P.ARCHIVE / "scratch_engine_b" / "13") + "/"; os.makedirs(S, exist_ok=True)
a = gdal.Open(B + "nlcd_2001_land_cover.tif"); b = gdal.Open(B + "nlcd_2021_land_cover.tif")
assert a.GetGeoTransform() == b.GetGeoTransform() and a.RasterXSize == b.RasterXSize and a.RasterYSize == b.RasterYSize
gdal.VectorTranslate(S + "county5070.gpkg", B + "county.gpkg", dstSRS="EPSG:5070", format="GPKG", layerName="c")
gt = a.GetGeoTransform(); nx, ny = a.RasterXSize, a.RasterYSize
mask = gdal.Rasterize(S + "mask.tif", S + "county5070.gpkg", format="GTiff", outputType=gdal.GDT_Byte, width=nx, height=ny,
    outputBounds=[gt[0], gt[3] + gt[5] * ny, gt[0] + gt[1] * nx, gt[3]], burnValues=[1], initValues=[0])
m = mask.GetRasterBand(1).ReadAsArray() == 1
c01 = a.GetRasterBand(1).ReadAsArray(); c21 = b.GetRasterBand(1).ReadAsArray()
sel = m & np.isin(c01, [41, 42, 43]) & np.isin(c21, [21, 22, 23, 24])
n = int(sel.sum()); acres = n * 900 / 4046.8564224
print("county cells", m.sum(), "forest01 in county", int((m & np.isin(c01, [41,42,43])).sum()), "cells", n, "acres", acres)
with open(OUT, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["acres"]); w.writerow([round(acres, 3)])
