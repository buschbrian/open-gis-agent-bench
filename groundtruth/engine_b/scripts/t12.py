import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import numpy as np, csv, json
import rasterio
from rasterio.warp import reproject, Resampling
from rasterstats import zonal_stats
import duckdb, shapely
B = str(P.TASKS / "12" / "inputs") + "/"; P = "S2C_12TVL_20260730_"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "12") + "/park_ndvi.csv"
stac = json.load(open(B + "S2C_T12TVL_20260730T181809_L2A.json"))["assets"]
def sc(k):
    r = stac[k]["raster:bands"][0]; return r["scale"], r["offset"], r["nodata"]
def refl(path, key):
    s, o, nd = sc(key)
    with rasterio.open(path) as ds:
        a = ds.read(1).astype(np.float64); prof = (ds.transform, ds.shape, ds.crs)
    a[a == nd] = np.nan
    return a * s + o, prof
red, (tf, shp, crs) = refl(B + P + "B04.tif", "red")
nir, _ = refl(B + P + "B08.tif", "nir")
with rasterio.open(B + P + "SCL.tif") as ds:
    scl = np.zeros(shp, np.uint8)
    reproject(ds.read(1), scl, src_transform=ds.transform, src_crs=ds.crs, dst_transform=tf, dst_crs=crs, resampling=Resampling.nearest)
good = np.isin(scl, [4, 5, 7])
with np.errstate(invalid="ignore", divide="ignore"):
    ndvi = (nir - red) / (nir + red)
ndvi[~good | ~np.isfinite(ndvi)] = np.nan
print("out-of-range", int((np.abs(ndvi[np.isfinite(ndvi)])>1).sum()))
print("shape", shp, "valid", np.isfinite(ndvi).sum(), "ndvi range", np.nanmin(ndvi), np.nanmax(ndvi))
con = duckdb.connect(); con.execute("LOAD spatial")
rows = con.execute(f"select park_id, ST_AsWKB(geom) from ST_Read('{B}millcreek_parks.gpkg') order by park_id").fetchall()
geoms = [shapely.from_wkb(bytes(r[1])).__geo_interface__ for r in rows]
zs = zonal_stats(geoms, ndvi, affine=tf, nodata=np.nan, all_touched=False, stats=["count", "mean"])
out = []
for (pid, _), z in zip(rows, zs):
    print(pid, z["count"], z["mean"])
    if z["count"] and z["count"] >= 10: out.append((pid, round(z["mean"], 5)))
with open(OUT, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["park_id", "mean_ndvi"]); w.writerows(out)
print(len(out), "parks written")
