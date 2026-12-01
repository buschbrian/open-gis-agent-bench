import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import numpy as np, csv, os, subprocess
from osgeo import gdal, ogr, osr
gdal.UseExceptions()
B = str(P.TASKS / "07" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "07") + "/steep_share.csv"
SCR = str(P.ARCHIVE / "scratch_engine_b" / "07") + "/"; os.makedirs(SCR, exist_ok=True)
ds = gdal.Open(B + "USGS_13_n41w112_clip.tif"); gt = ds.GetGeoTransform()
b = ds.GetRasterBand(1); nd = b.GetNoDataValue(); z = b.ReadAsArray().astype(np.float64)
ny, nx = z.shape
valid = (z != nd) & np.isfinite(z)
z[~valid] = np.nan
lat = gt[3] + gt[5] * (np.arange(ny) + 0.5)
a, f = 6378137.0, 1 / 298.257222101004
e2 = f * (2 - f)
phi = np.radians(lat)
w = np.sqrt(1 - e2 * np.sin(phi) ** 2)
M = a * (1 - e2) / w ** 3; N = a / w
dy = np.radians(abs(gt[5])) * M
dx = np.radians(gt[1]) * N * np.cos(phi)
dx = dx[:, None]; dy = dy[:, None]
zz = z
def sh(di, dj):
    out = np.full_like(zz, np.nan)
    ys = slice(max(0, -di), ny - max(0, di)); yd = slice(max(0, di), ny - max(0, -di))
    xs = slice(max(0, -dj), nx - max(0, dj)); xd = slice(max(0, dj), nx - max(0, -dj))
    out[ys, xs] = zz[yd, xd]
    return out
# neighbour (di,dj): value at row i+di, col j+dj
a_, b_, c_ = sh(-1,-1), sh(-1,0), sh(-1,1)
d_, f_ = sh(0,-1), sh(0,1)
g_, h_, i_ = sh(1,-1), sh(1,0), sh(1,1)
dzdx = ((c_ + 2*f_ + i_) - (a_ + 2*d_ + g_)) / (8 * dx)
dzdy = ((g_ + 2*h_ + i_) - (a_ + 2*b_ + c_)) / (8 * dy)   # rows increase southward: south minus north
slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
slope[~valid] = np.nan
ok = np.isfinite(slope)
print("slope range", np.nanmin(slope), np.nanmax(slope), "valid", ok.sum())
# municipalities -> 4269 -> centre rule rasterize
src = ogr.Open(B + "municipalities.gpkg"); lyr = src.GetLayer(0)
names = [(ft.GetFID(), ft.GetField("municipality")) for ft in lyr]
gj = SCR + "/muni4269.gpkg"
if os.path.exists(gj): os.remove(gj)
gdal.VectorTranslate(gj, B + "municipalities.gpkg", dstSRS="EPSG:4269", format="GPKG", layerName="m")
rows = []
for fid, name in names:
    r = gdal.Rasterize("", gj, format="MEM", outputType=gdal.GDT_Byte, width=nx, height=ny,
                       outputBounds=[gt[0], gt[3] + gt[5]*ny, gt[0] + gt[1]*nx, gt[3]],
                       burnValues=[1], initValues=[0], SQLStatement=f"select geom from m where municipality='{name}'", SQLDialect="OGRSQL")
    m = r.GetRasterBand(1).ReadAsArray() == 1
    tot = (m & ok).sum(); st = (m & ok & (slope > 30)).sum()
    rows.append((name, 100.0 * st / tot)); print(name, m.sum(), tot, st, rows[-1][1])
with open(OUT, "w", newline="") as fh:
    wr = csv.writer(fh); wr.writerow(["municipality", "pct_steep"]); wr.writerows((n, round(p, 4)) for n, p in rows)
