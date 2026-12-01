import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import numpy as np, csv, os, subprocess
from osgeo import gdal, ogr, osr
from pyproj import Transformer
gdal.UseExceptions()
B = str(P.TASKS / "09" / "inputs") + "/"
O = str(P.ROOT / "groundtruth" / "engine_b" / "09") + "/"
S = str(P.ARCHIVE / "scratch_engine_b" / "09") + "/"; os.makedirs(S, exist_ok=True)
PIXI = ["pixi", "run", "--manifest-path", str(P.ROOT / "env" / "pixi.toml"), "whitebox_tools"]
def wbt(tool, **kw):
    cmd = PIXI + [f"-r={tool}", f"--wd={S}"] + [f"--{k}={v}" for k, v in kw.items()]
    r = subprocess.run(cmd, capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
gdal.Translate(S + "dem_plain.tif", B + "dem_10m_utm12n.tif", creationOptions=["COMPRESS=NONE"])
ds = gdal.Open(S + "dem_plain.tif"); gt = ds.GetGeoTransform(); b = ds.GetRasterBand(1); z = b.ReadAsArray().astype(float); nd = b.GetNoDataValue()
z[z == nd] = -np.inf
ny, nx = z.shape
x, y = Transformer.from_crs(4269, 26912, always_xy=True).transform(-111.75966, 40.70695)
cx = gt[0] + gt[1] * (np.arange(nx) + 0.5); cy = gt[3] + gt[5] * (np.arange(ny) + 0.5)
d = np.hypot(cx[None, :] - x, cy[:, None] - y)
zz = np.where(d <= 50.0, z, -np.inf)
i, j = np.unravel_index(np.argmax(zz), zz.shape)
px, py = cx[j], cy[i]
print("pt", x, y, "observer", i, j, px, py, "z", z[i, j], "ties", (zz == zz[i, j]).sum(), "ncand", (d <= 50).sum())
shp = S + "obs.shp"; drv = ogr.GetDriverByName("ESRI Shapefile")
if os.path.exists(shp): drv.DeleteDataSource(shp)
srs = osr.SpatialReference(); srs.ImportFromEPSG(26912)
ods = drv.CreateDataSource(shp); ol = ods.CreateLayer("obs", srs, ogr.wkbPoint); ft = ogr.Feature(ol.GetLayerDefn())
p = ogr.Geometry(ogr.wkbPoint); p.AddPoint(px, py); ft.SetGeometry(p); ol.CreateFeature(ft); ods = None
wbt("Viewshed", dem=S + "dem_plain.tif", stations=shp, output="vs.tif", height="1.75")
v = gdal.Open(S + "vs.tif"); va = v.GetRasterBand(1).ReadAsArray(); vnd = v.GetRasterBand(1).GetNoDataValue()
print("vs unique", np.unique(va)[:10], "nodata", vnd)
dd = np.hypot(cx[None, :] - px, cy[:, None] - py)
vis = (va > 0) & (va != vnd) & (dd <= 10000.0) & (z > -np.inf)
n = int(vis.sum()); print("cells", n, "km2", n * 100 / 1e6)
mem = gdal.GetDriverByName("MEM").Create("", nx, ny, 1, gdal.GDT_Byte); mem.SetGeoTransform(gt); mem.SetProjection(ds.GetProjection())
mem.GetRasterBand(1).WriteArray(vis.astype(np.uint8))
gp = O + "viewshed.gpkg"
if os.path.exists(gp): os.remove(gp)
out = ogr.GetDriverByName("GPKG").CreateDataSource(gp); lyr = out.CreateLayer("viewshed", srs, ogr.wkbPolygon)
lyr.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
gdal.Polygonize(mem.GetRasterBand(1), mem.GetRasterBand(1), lyr, 0)
lyr.SetAttributeFilter("v=0"); dels = [f.GetFID() for f in lyr]; lyr.SetAttributeFilter(None)
for fid in dels: lyr.DeleteFeature(fid)
area = sum(f.GetGeometryRef().GetArea() for f in lyr) / 1e6
print("polygons", lyr.GetFeatureCount(), "poly area", area); out = None
with open(O + "viewshed_area.csv", "w", newline="") as fh:
    wr = csv.writer(fh); wr.writerow(["visible_km2"]); wr.writerow([round(area, 4)])
