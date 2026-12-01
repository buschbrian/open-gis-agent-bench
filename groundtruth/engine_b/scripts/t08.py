import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import numpy as np, csv, os, subprocess
from osgeo import gdal, ogr, osr
from pyproj import Transformer
gdal.UseExceptions()
B = str(P.TASKS / "08" / "inputs") + "/"
O = str(P.ROOT / "groundtruth" / "engine_b" / "08") + "/"
S = str(P.ARCHIVE / "scratch_engine_b" / "08") + "/"; os.makedirs(S, exist_ok=True)
PIXI = ["pixi", "run", "--manifest-path", str(P.ROOT / "env" / "pixi.toml"), "whitebox_tools"]
def wbt(tool, **kw):
    cmd = PIXI + [f"-r={tool}", f"--wd={S}"] + [f"--{k}={v}" for k, v in kw.items()]
    r = subprocess.run(cmd, capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
gdal.Translate(S + "dem_plain.tif", B + "dem_10m_utm12n.tif", creationOptions=["COMPRESS=NONE"])
dem = S + "dem_plain.tif"
wbt("FillDepressions", dem=dem, output="filled.tif", fix_flats="true")
wbt("D8Pointer", dem=S + "filled.tif", output="d8.tif")
wbt("D8FlowAccumulation", i=S + "filled.tif", output="acc.tif", out_type="cells")
g = [l.split(",") for l in open(B + "gauge.csv").read().strip().splitlines()][1]
x, y = Transformer.from_crs(4269, 26912, always_xy=True).transform(float(g[3]), float(g[2]))
print("gauge", x, y)
ds = gdal.Open(S + "acc.tif"); gt = ds.GetGeoTransform(); acc = ds.GetRasterBand(1).ReadAsArray(); nd = ds.GetRasterBand(1).GetNoDataValue()
ny, nx = acc.shape
cx = gt[0] + gt[1] * (np.arange(nx) + 0.5); cy = gt[3] + gt[5] * (np.arange(ny) + 0.5)
d = np.hypot(cx[None, :] - x, cy[:, None] - y)
cand = (d <= 100.0) & (acc != nd) & np.isfinite(acc)
a2 = np.where(cand, acc, -np.inf)
i, j = np.unravel_index(np.argmax(a2), a2.shape)
print("snap cell", i, j, "acc", acc[i, j], "dist", d[i, j], "ncand", cand.sum(), "ties", (a2 == a2[i, j]).sum())
px, py = cx[j], cy[i]
shp = S + "pp.shp"
drv = ogr.GetDriverByName("ESRI Shapefile")
if os.path.exists(shp): drv.DeleteDataSource(shp)
ods = drv.CreateDataSource(shp); srs = osr.SpatialReference(); srs.ImportFromEPSG(26912)
ol = ods.CreateLayer("pp", srs, ogr.wkbPoint); ft = ogr.Feature(ol.GetLayerDefn()); p = ogr.Geometry(ogr.wkbPoint); p.AddPoint(px, py); ft.SetGeometry(p); ol.CreateFeature(ft); ods = None
wbt("Watershed", d8_pntr=S + "d8.tif", pour_pts=shp, output="ws.tif")
w = gdal.Open(S + "ws.tif"); wa = w.GetRasterBand(1).ReadAsArray(); wnd = w.GetRasterBand(1).GetNoDataValue()
m = (wa > 0) & (wa != wnd)
print("cells", m.sum(), "km2", m.sum() * 100 / 1e6)
mem = gdal.GetDriverByName("MEM").Create("", nx, ny, 1, gdal.GDT_Byte); mem.SetGeoTransform(gt); mem.SetProjection(ds.GetProjection())
mem.GetRasterBand(1).WriteArray(m.astype(np.uint8))
gp = O + "watershed.gpkg"
if os.path.exists(gp): os.remove(gp)
out = ogr.GetDriverByName("GPKG").CreateDataSource(gp); lyr = out.CreateLayer("watershed", srs, ogr.wkbPolygon)
lyr.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
gdal.Polygonize(mem.GetRasterBand(1), mem.GetRasterBand(1), lyr, 0)
# keep only value 1
lyr.SetAttributeFilter("v=0")
dels = [f.GetFID() for f in lyr]; lyr.SetAttributeFilter(None)
for fid in dels: lyr.DeleteFeature(fid)
area = sum(f.GetGeometryRef().GetArea() for f in lyr) / 1e6
print("polygons", lyr.GetFeatureCount(), "area", area); out = None
with open(O + "watershed_area.csv", "w", newline="") as fh:
    wr = csv.writer(fh); wr.writerow(["area_km2"]); wr.writerow([round(area, 4)])
