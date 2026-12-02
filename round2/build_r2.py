"""Round 2: build frozen inputs for tasks 21 to 23 and compute engine A ground truth.

Run: pixi run --manifest-path $GISBENCH_HOME/env/pixi.toml python build_r2.py [inputs|21|22|23 ...]
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import json
import math
import pathlib
import shutil
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.features
from shapely.geometry import LineString, Point, shape

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = P.DATA / "round2"
TASKS = P.TASKS
GT = ROOT / "groundtruth"
ACRE = 4046.8564224
SCENE = {"pre_20250618": "S2C_T12STG_20250618", "post_20250819": "S2A_T12STG_20250819",
         "post_20250916": "S2C_T12STG_20250916"}
CLASSES = [("low", 0.10, 0.27), ("moderate_low", 0.27, 0.44), ("moderate_high", 0.44, 0.66), ("high", 0.66, 99)]
BAD_SCL = [0, 1, 3, 8, 9, 10, 11]


def fresh(tid):
    d = TASKS / tid / "inputs"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    return d


def inputs():
    d = fresh("21")
    shutil.copy(DATA / "forsyth_perimeter_wfigs.geojson", d / "forsyth_final_perimeter.geojson")
    for key, stem in SCENE.items():
        for b in ["B08", "B8A", "B12", "SCL"]:
            shutil.copy(DATA / f"{key}_{b}.tif", d / f"{stem}_{b}.tif")
        item = next(DATA.glob(f"{key}_S2*_L2A.json"))
        shutil.copy(item, d / f"{stem}_L2A.json")
    d = fresh("22")
    for f in ["dem_10m_utm12n.tif", "gauge.csv", "streams_nhd.gpkg"]:
        shutil.copy(TASKS / "08" / "inputs" / f, d / f)
    d = fresh("23")
    for f in (TASKS / "07" / "inputs").iterdir():
        shutil.copy(f, d / f.name)
    shutil.copy(ROOT / "round2" / "colleague_steep_share.py", d / "steep_share.py")
    shutil.copy(ROOT / "round2" / "steep_share_colleague.csv",
                d / "steep_share_colleague.csv")
    print("inputs built")


def read(path, out_shape=None):
    with rasterio.open(path) as r:
        if out_shape:
            a = r.read(1, out_shape=out_shape, resampling=rasterio.enums.Resampling.nearest)
            tr = r.transform * r.transform.scale(r.width / out_shape[1], r.height / out_shape[0])
        else:
            a, tr = r.read(1), r.transform
        return a, tr, r.crs


def dnbr_acres(post, nir, offset=True, keep_scl=None):
    d = TASKS / "21" / "inputs"
    ref_shape = read(d / f"{SCENE['pre_20250618']}_{nir}.tif")[0].shape
    scale = (lambda a: a * 1e-4 - 0.1) if offset else (lambda a: a * 1e-4)
    nbr, valid = {}, None
    for key in ["pre_20250618", post]:
        n, tr, crs = read(d / f"{SCENE[key]}_{nir}.tif")
        s = read(d / f"{SCENE[key]}_B12.tif", out_shape=ref_shape)[0]
        scl = read(d / f"{SCENE[key]}_SCL.tif", out_shape=ref_shape)[0]
        n, s = scale(n.astype("float64")), scale(s.astype("float64"))
        with np.errstate(divide="ignore", invalid="ignore"):
            nbr[key] = (n - s) / (n + s)
        ok = (~np.isin(scl, BAD_SCL)) if keep_scl is None else np.isin(scl, keep_scl)
        ok &= np.isfinite(nbr[key])
        valid = ok if valid is None else valid & ok
    dn = nbr["pre_20250618"] - nbr[post]
    per = gpd.read_file(d / "forsyth_final_perimeter.geojson").to_crs(crs)
    inside = rasterio.features.geometry_mask(list(per.geometry), dn.shape, tr, invert=True)
    px = abs(tr.a * tr.e)
    out = {}
    for name, lo, hi in CLASSES:
        out[name] = round(float(((dn >= lo) & (dn < hi) & inside & valid).sum() * px / ACRE), 2)
    out["_masked_inside_acres"] = round(float((inside & ~valid).sum() * px / ACRE), 2)
    return out


def t21():
    rows = {}
    for post in ["post_20250819", "post_20250916"]:
        for nir in ["B8A", "B08"]:
            name = f"{post[5:]}_{nir}"
            r = dnbr_acres(post, nir)
            rows[name] = r
            vd = GT / "21" / name
            vd.mkdir(parents=True, exist_ok=True)
            pd.DataFrame({"severity_class": [c[0] for c in CLASSES], "acres": [r[c[0]] for c in CLASSES]}).to_csv(
                vd / "burn_severity.csv", index=False)
    traps = {"no_offset_0916_B8A": dnbr_acres("post_20250916", "B8A", offset=False),
             "keep_scl_457_0916_B8A": dnbr_acres("post_20250916", "B8A", keep_scl=[4, 5, 7])}
    (GT / "21" / "variants_and_traps.json").write_text(json.dumps({"variants": rows, "traps": traps}, indent=1))
    print(json.dumps({"variants": rows, "traps": traps}, indent=1))


def t22():
    from pysheds.grid import Grid

    d = TASKS / "22" / "inputs"
    dem_path = str(d / "dem_10m_utm12n.tif")
    g = pd.read_csv(d / "gauge.csv")
    gx, gy = gpd.GeoSeries([Point(g.longitude[0], g.latitude[0])], crs="EPSG:4326").to_crs(26912).iloc[0].coords[0]
    grid = Grid.from_raster(dem_path)
    dem = grid.read_raster(dem_path)
    filled = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem)))
    dirmap = (64, 128, 1, 2, 4, 8, 16, 32)
    fdir = np.asarray(grid.flowdir(filled, dirmap=dirmap))
    acc = np.asarray(grid.accumulation(grid.flowdir(filled, dirmap=dirmap), dirmap=dirmap))
    with rasterio.open(dem_path) as r:
        tr, crs, z = r.transform, r.crs, r.read(1)
    inv = ~tr
    c0, r0 = (int(v) for v in inv * (gx, gy))
    best, rc = -1, None
    for rr in range(r0 - 11, r0 + 12):
        for cc in range(c0 - 11, c0 + 12):
            x, y = tr * (cc + 0.5, rr + 0.5)
            if (x - gx) ** 2 + (y - gy) ** 2 <= 100 ** 2 and acc[rr, cc] > best:
                best, rc = acc[rr, cc], (rr, cc)
    sx, sy = tr * (rc[1] + 0.5, rc[0] + 0.5)
    catch = np.asarray(grid.catchment(x=sx, y=sy, fdir=grid.flowdir(filled, dirmap=dirmap), dirmap=dirmap,
                                      xytype="coordinate")).astype(bool)
    # flow distance to the outlet along D8 (diagonal steps are 10*sqrt(2) m)
    offs = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
    rows_i, cols_i = np.nonzero(catch)
    order = np.argsort(-acc[rows_i, cols_i], kind="stable")
    dist = np.full(catch.shape, np.nan)
    dist[rc] = 0.0
    cell = abs(tr.a)
    for k in order:
        r_, c_ = rows_i[k], cols_i[k]
        if (r_, c_) == rc:
            continue
        dr, dc = offs[int(fdir[r_, c_])]
        dist[r_, c_] = dist[r_ + dr, c_ + dc] + cell * (math.sqrt(2) if dr and dc else 1.0)
    src = np.unravel_index(np.nanargmax(dist), dist.shape)
    path, (r_, c_) = [], src
    while True:
        path.append(tr * (c_ + 0.5, r_ + 0.5))
        if (r_, c_) == rc:
            break
        dr, dc = offs[int(fdir[r_, c_])]
        r_, c_ = r_ + dr, c_ + dc
    out = GT / "22" / "engine_a"
    out.mkdir(parents=True, exist_ok=True)
    geoms = [shape(gm) for gm, v in rasterio.features.shapes(catch.astype("uint8"), mask=catch, transform=tr) if v]
    gpd.GeoDataFrame(geometry=[gpd.GeoSeries(geoms).union_all()], crs=crs).to_file(out / "watershed.gpkg")
    gpd.GeoDataFrame(geometry=[LineString(path)], crs=crs).to_file(out / "longest_flow_path.gpkg")
    zc = z[catch]
    lo, hi = int(math.floor(zc.min() / 100) * 100), int(math.ceil(zc.max() / 100) * 100)
    edges = list(range(lo, hi + 100, 100))
    hyp = [(a, a + 100, round(100 * float(((zc >= a) & (zc < a + 100)).sum()) / zc.size, 4)) for a in edges[:-1]]
    pd.DataFrame(hyp, columns=["band_min_m", "band_max_m", "pct_area"]).to_csv(out / "hypsometry.csv", index=False)
    sxy = path[0]
    pd.DataFrame({"area_km2": [round(catch.sum() * cell * cell / 1e6, 4)],
                  "longest_flow_path_km": [round(float(np.nanmax(dist)) / 1000, 4)],
                  "source_x": [round(sxy[0], 1)], "source_y": [round(sxy[1], 1)]}).to_csv(out / "summary.csv", index=False)
    print(pd.read_csv(out / "summary.csv").to_string(), "\n", pd.read_csv(out / "hypsometry.csv").to_string())


def t23():
    for name, src in [("engine_a", GT / "07"), ("engine_b", GT / "engine_b" / "07")]:
        out = GT / "23" / name
        out.mkdir(parents=True, exist_ok=True)
        shutil.copy(src / "steep_share.csv", out / "steep_share.csv")
    print("23 ground truth = task 07 answers (engine A and B)")


if __name__ == "__main__":
    steps = sys.argv[1:] or ["inputs", "21", "22", "23"]
    for s in steps:
        {"inputs": inputs, "21": t21, "22": t22, "23": t23}[s]()
