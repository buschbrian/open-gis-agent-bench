import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import csv, os, subprocess
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ogr.UseExceptions()
IN = str(P.TASKS / "22" / "inputs") + "/"
SC = str(P.ARCHIVE / "scratch_engine_b_r2" / "t22") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "22") + "/"
os.makedirs(OUT, exist_ok=True)


def sh(*a):
    r = subprocess.run(list(a), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    return r.stdout


def wbt(tool, **kw):
    args = ["whitebox_tools", f"--run={tool}"] + [f"--{k}={v}" for k, v in kw.items()]
    out = sh(*args)
    print(tool, out.strip().splitlines()[-1] if out.strip() else "")


dem = SC + "dem.tif"
sh("gdal_translate", "-co", "COMPRESS=NONE", "-co", "PREDICTOR=1", IN + "dem_10m_utm12n.tif", dem)

wbt("FillDepressions", dem=dem, output=SC + "filled.tif", fix_flats="true")
wbt("D8Pointer", dem=SC + "filled.tif", output=SC + "ptr.tif")
wbt("D8FlowAccumulation", input=SC + "ptr.tif", output=SC + "acc.tif", out_type="cells", pntr="true")

# gauge to EPSG:26912 point shapefile
row = next(csv.DictReader(open(IN + "gauge.csv")))
src, dst = osr.SpatialReference(), osr.SpatialReference()
src.ImportFromEPSG(4326)
dst.ImportFromEPSG(26912)
for s in (src, dst):
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
gx, gy, _ = osr.CoordinateTransformation(src, dst).TransformPoint(float(row["longitude"]), float(row["latitude"]))
print("gauge", gx, gy)


def point_shp(path, x, y):
    ds = ogr.GetDriverByName("ESRI Shapefile").CreateDataSource(path)
    lyr = ds.CreateLayer("p", dst, ogr.wkbPoint)
    lyr.CreateField(ogr.FieldDefn("id", ogr.OFTInteger))
    f = ogr.Feature(lyr.GetLayerDefn())
    f.SetField("id", 1)
    g = ogr.Geometry(ogr.wkbPoint)
    g.AddPoint(x, y)
    f.SetGeometry(g)
    lyr.CreateFeature(f)
    ds = None


for ext in ("shp", "shx", "dbf", "prj"):
    for n in ("gauge", "snapped"):
        p = f"{SC}{n}.{ext}"
        if os.path.exists(p):
            os.remove(p)
point_shp(SC + "gauge.shp", gx, gy)
wbt("SnapPourPoints", pour_pts=SC + "gauge.shp", flow_accum=SC + "acc.tif", output=SC + "snapped.shp", snap_dist=100)
sds = ogr.Open(SC + "snapped.shp")
sf = sds.GetLayer(0).GetNextFeature()
sp = sf.GetGeometryRef()
print("snapped", sp.GetX(), sp.GetY())

wbt("Watershed", d8_pntr=SC + "ptr.tif", pour_pts=SC + "snapped.shp", output=SC + "ws.tif", esri_pntr="false")
wbt("LongestFlowpath", dem=SC + "filled.tif", basins=SC + "ws.tif", output=SC + "lfp.shp")

ws = gdal.Open(SC + "ws.tif")
a = ws.ReadAsArray()
mask = a > 0
print("ws cells", mask.sum(), "nodata", ws.GetRasterBand(1).GetNoDataValue())
area_km2 = mask.sum() * 100 / 1e6

# watershed polygon (dissolved to one feature)
mk = SC + "ws_mask.tif"
m = gdal.GetDriverByName("GTiff").Create(mk, ws.RasterXSize, ws.RasterYSize, 1, gdal.GDT_Byte)
m.SetGeoTransform(ws.GetGeoTransform())
m.SetProjection(dst.ExportToWkt())
m.GetRasterBand(1).WriteArray(mask.astype(np.uint8))
m.GetRasterBand(1).SetNoDataValue(0)
m = None
if os.path.exists(OUT + "watershed.gpkg"):
    os.remove(OUT + "watershed.gpkg")
sh("python", "-m", "osgeo_utils.gdal_polygonize", mk, "-f", "GPKG", OUT + "watershed.gpkg", "watershed", "value")

# hypsometry from the original DEM
d = gdal.Open(IN + "dem_10m_utm12n.tif").ReadAsArray()
z = d[mask]
lo, hi = int(np.floor(z.min() / 100) * 100), int(np.floor(z.max() / 100) * 100) + 100
with open(OUT + "hypsometry.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["band_min_m", "band_max_m", "pct_area"])
    for b in range(lo, hi, 100):
        n = ((z >= b) & (z < b + 100)).sum()
        w.writerow([b, b + 100, f"{100 * n / z.size:.4f}"])

# longest flow path
lds = ogr.Open(SC + "lfp.shp")
lyr = lds.GetLayer(0)
feat = lyr.GetNextFeature()
line = feat.GetGeometryRef()
pts = line.GetPoints()
print("lfp features", lyr.GetFeatureCount(), "npts", len(pts), "first", pts[0], "last", pts[-1])
length_km = line.Length() / 1000
# start is the end farthest upstream: highest DEM elevation of the two ends
gt = ws.GetGeoTransform()
def elev(p):
    return d[int((gt[3] - p[1]) // 10), int((p[0] - gt[0]) // 10)]
start = max((pts[0], pts[-1]), key=elev)
if os.path.exists(OUT + "longest_flow_path.gpkg"):
    os.remove(OUT + "longest_flow_path.gpkg")
sh("ogr2ogr", "-f", "GPKG", "-a_srs", "EPSG:26912", "-nln", "longest_flow_path", OUT + "longest_flow_path.gpkg", SC + "lfp.shp")
with open(OUT + "summary.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["area_km2", "longest_flow_path_km", "source_x", "source_y"])
    w.writerow([f"{area_km2:.3f}", f"{length_km:.3f}", f"{start[0]:.1f}", f"{start[1]:.1f}"])
print("area", area_km2, "lfp km", length_km, "start", start, "elev", elev(start), "zrange", z.min(), z.max())
