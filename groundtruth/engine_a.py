"""Engine A ground truth: GeoPandas, Rasterio, GDAL, pysheds, gdal_viewshed, esda.

Writes each task's deliverables to groundtruth/<id>/ in the exact contract format.
Run: pixi run --manifest-path $GISBENCH_HOME/env/pixi.toml python engine_a.py [ids...]
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import json
import math
import pathlib
import re
import subprocess
import sys
import tempfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.features
from osgeo import gdal
from scipy.spatial import cKDTree
from shapely.geometry import Point, shape

gdal.UseExceptions()

TASKS = P.TASKS
OUT = pathlib.Path(__file__).parent
UTM = "EPSG:26912"
ACRE = 4046.8564224


def inp(tid, name):
    return TASKS / tid / "inputs" / name


def out(tid, name):
    d = OUT / tid
    d.mkdir(parents=True, exist_ok=True)
    return d / name


def open_schools(path):
    s = gpd.read_file(path)
    dc = s["dateclosed"]
    closed = dc.notna() & ~dc.astype(str).str.strip().isin(["", "NaT", "None", "nan"])
    online = s["onlineschool"].fillna("").astype(str).str.upper().eq("Y")
    return s[~closed & ~online]


def t00():
    st = gpd.read_file(inp("00", "fire_stations.gpkg"))
    m = gpd.read_file(inp("00", "municipalities.gpkg"))
    j = gpd.sjoin(st, m, predicate="within")
    n = j.groupby("municipality").size()
    df = pd.DataFrame({"municipality": m.municipality, "stations": m.municipality.map(n).fillna(0).astype(int)})
    df.to_csv(out("00", "stations_per_municipality.csv"), index=False)


def t01():
    pts = gpd.read_parquet(inp("01", "address_points.parquet")).to_crs(UTM)
    m = gpd.read_file(inp("01", "municipalities.gpkg")).to_crs(UTM)
    c = gpd.read_file(inp("01", "county.gpkg")).to_crs(UTM)
    pts = pts[pts.within(c.geometry.iloc[0])]
    j = gpd.sjoin(pts, m[["municipality", "geometry"]], predicate="within", how="left")
    j = j[~j.index.duplicated(keep="first")]
    counts = j["municipality"].fillna("UNINCORPORATED").value_counts()
    names = list(m.municipality) + ["UNINCORPORATED"]
    df = pd.DataFrame({"municipality": names, "address_points": [int(counts.get(n, 0)) for n in names]})
    df.to_csv(out("01", "address_counts.csv"), index=False)


DIRS = {"NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W", "N": "N", "S": "S", "E": "E", "W": "W"}
# Exactly the spellings the task 02 prompt lists; nothing else in street names changes.
TYPES = {
    "STREET": "ST", "AVENUE": "AVE", "DRIVE": "DR", "ROAD": "RD", "BOULEVARD": "BLVD", "LANE": "LN",
    "CIRCLE": "CIR", "COURT": "CT", "PLACE": "PL", "PARKWAY": "PKWY", "HIGHWAY": "HWY",
}


def parse_station(addr, types):
    street, _, rest = addr.partition(",")
    street = re.sub(r"\([^)]*\)", " ", street)
    zipcode = re.findall(r"\b(\d{5})\b", rest)
    toks = street.upper().replace(".", "").split()
    num = toks.pop(0)
    pre = DIRS.get(toks[0], "") if len(toks) > 1 and toks[0] in DIRS else ""
    if pre:
        toks.pop(0)
    suf = ""
    if len(toks) > 1 and toks[-1] in DIRS:
        suf = DIRS[toks.pop()]
    typ = ""
    if len(toks) > 1 and TYPES.get(toks[-1], toks[-1]) in types:
        typ = TYPES.get(toks[-1], toks[-1])
        toks.pop()
    return {"num": num, "pre": pre, "name": " ".join(toks), "type": typ, "suf": suf,
            "zip": zipcode[-1] if zipcode else ""}


def norm(v, table=None):
    v = "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v).strip().upper()
    return table.get(v, v) if table else v


def t02():
    st = pd.read_csv(inp("02", "fire_stations.csv"), dtype=str)
    ap = gpd.read_parquet(inp("02", "address_points.parquet")).to_crs(UTM)
    key = pd.DataFrame({
        "num": ap.addnum.map(norm), "pre": ap.prefixdir.map(lambda v: norm(v, DIRS)),
        "name": ap.streetname.map(norm), "type": ap.streettype.map(lambda v: norm(v, TYPES)),
        "suf": ap.suffixdir.map(lambda v: norm(v, DIRS)), "zip": ap.zipcode.map(norm),
        "x": ap.geometry.x, "y": ap.geometry.y,
    })
    rows, accept, notes = [], {}, []
    types = set(key.type) - {""}
    for _, s in st.iterrows():
        p = parse_station(s.address, types)
        c = key[(key.num == p["num"]) & (key.pre == p["pre"]) & (key.name == p["name"]) & (key.suf == p["suf"])]
        if p["type"]:
            c = c[c.type == p["type"]]
        if c.zip.nunique() > 1:
            cz = c[c.zip == p["zip"]]
            notes.append(f"{s.station_id}: {c.zip.nunique()} ZIPs, kept {len(cz)} in {p['zip']}")
            c = cz
        if len(c):
            rows.append({"station_id": s.station_id, "matched": "Y", "x": round(c.x.iloc[0], 2),
                         "y": round(c.y.iloc[0], 2)})
            accept[s.station_id] = c[["x", "y"]].round(2).values.tolist()
        else:
            rows.append({"station_id": s.station_id, "matched": "N", "x": "", "y": ""})
            notes.append(f"{s.station_id}: no match for {p}")
    pd.DataFrame(rows).to_csv(out("02", "geocoded_stations.csv"), index=False)
    out("02", "accepted_points.json").write_text(json.dumps(accept))
    out("02", "notes.txt").write_text("\n".join(notes))


def t03():
    s = open_schools(inp("03", "schools.gpkg")).to_crs(UTM)
    t = gpd.read_file(inp("03", "tracts_2020.gpkg")).to_crs(UTM)
    j = gpd.sjoin(s, t[["geoid", "geometry"]], predicate="within")
    n = j.groupby("geoid").size()
    pd.DataFrame({"geoid": t.geoid, "schools": t.geoid.map(n).fillna(0).astype(int)}).to_csv(
        out("03", "schools_per_tract.csv"), index=False)


def t04():
    lo = gpd.read_file(inp("04", "land_ownership.gpkg")).to_crs(UTM)
    c = gpd.read_file(inp("04", "county.gpkg")).to_crs(UTM)
    lo["geometry"] = lo.geometry.make_valid()
    x = gpd.overlay(lo[["agency", "geometry"]], c[["geometry"]], how="intersection", keep_geom_type=True)
    x = x.dissolve("agency")
    acres = (x.area / ACRE).round(1)
    acres = acres[acres > 0]
    pd.DataFrame({"agency": acres.index, "acres": acres.values}).to_csv(out("04", "agency_acres.csv"), index=False)


def t05():
    p = gpd.read_file(inp("05", "parcels_lir.gpkg")).to_crs(UTM)
    f = gpd.read_file(inp("05", "quaternary_faults.geojson")).to_crs(UTM)
    m = gpd.read_file(inp("05", "millcreek_boundary.gpkg")).to_crs(UTM).geometry.iloc[0]
    p = p[p.centroid.within(m)].copy()
    faults = f.geometry.union_all()
    p["dist_m"] = p.distance(faults)
    hit = p[p.dist_m <= 152.4]
    ids = sorted(hit.parcel_id.astype(str).unique())
    pd.DataFrame({"parcel_id": ids}).to_csv(out("05", "parcels_near_faults.csv"), index=False)
    edge = p[(p.dist_m - 152.4).abs() <= 2.0].parcel_id.astype(str).unique().tolist()
    cen = p.centroid
    edge += p[cen.distance(m.boundary) <= 0.5].parcel_id.astype(str).unique().tolist()
    out("05", "excused.json").write_text(json.dumps(sorted(set(edge))))


def t06():
    t = gpd.read_file(inp("06", "tracts_2020.gpkg")).to_crs(UTM)
    parks = gpd.read_file(inp("06", "parks_local.gpkg")).to_crs(UTM)
    buf = parks.geometry.buffer(804.672, quad_segs=32).union_all()
    pct = t.geometry.intersection(buf).area / t.geometry.area * 100
    pd.DataFrame({"geoid": t.geoid, "pct_within": pct.round(3)}).to_csv(out("06", "tract_park_access.csv"), index=False)


def zonal_share(raster_path, vectors, name_col, test):
    with rasterio.open(raster_path) as r:
        a = r.read(1, masked=True)
        v = vectors.to_crs(r.crs)
        res = {}
        for _, row in v.iterrows():
            mask = rasterio.features.geometry_mask([row.geometry], a.shape, r.transform, invert=True)
            vals = a[mask]
            vals = vals.compressed() if np.ma.isMaskedArray(vals) else vals
            res[row[name_col]] = float(test(vals).sum() / vals.size * 100) if vals.size else float("nan")
    return res


def t07():
    m = gpd.read_file(inp("07", "municipalities.gpkg"))
    with tempfile.TemporaryDirectory() as td:
        utm = f"{td}/dem_utm.tif"
        slope = f"{td}/slope.tif"
        gdal.Warp(utm, str(inp("07", "USGS_13_n41w112_clip.tif")), dstSRS=UTM, xRes=10, yRes=10,
                  resampleAlg="bilinear", dstNodata=-9999, targetAlignedPixels=True)
        gdal.DEMProcessing(slope, utm, "slope", alg="Horn", computeEdges=False)
        res = zonal_share(slope, m, "municipality", lambda v: v > 30)
    pd.DataFrame({"municipality": list(res), "pct_steep": [round(v, 3) for v in res.values()]}).to_csv(
        out("07", "steep_share.csv"), index=False)


def snap_max_acc(acc, transform, x, y, radius=100.0):
    inv = ~transform
    col, row = inv * (x, y)
    r0, c0 = int(row), int(col)
    best, rc = -1, None
    k = int(radius // abs(transform.a)) + 1
    for r in range(r0 - k, r0 + k + 1):
        for c in range(c0 - k, c0 + k + 1):
            cx, cy = transform * (c + 0.5, r + 0.5)
            if (cx - x) ** 2 + (cy - y) ** 2 <= radius ** 2 and acc[r, c] > best:
                best, rc = acc[r, c], (r, c)
    return rc


def polygonize(mask, transform, crs):
    geoms = [shape(g) for g, v in rasterio.features.shapes(mask.astype("uint8"), mask=mask, transform=transform)
             if v == 1]
    return gpd.GeoDataFrame(geometry=[gpd.GeoSeries(geoms).union_all()], crs=crs)


def t08():
    from pysheds.grid import Grid

    dem_path = str(inp("08", "dem_10m_utm12n.tif"))
    g = pd.read_csv(inp("08", "gauge.csv"))
    gx, gy = gpd.GeoSeries([Point(g.longitude[0], g.latitude[0])], crs="EPSG:4326").to_crs(UTM).iloc[0].coords[0]
    grid = Grid.from_raster(dem_path)
    dem = grid.read_raster(dem_path)
    filled = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem)))
    dirmap = (64, 128, 1, 2, 4, 8, 16, 32)
    fdir = grid.flowdir(filled, dirmap=dirmap)
    acc = grid.accumulation(fdir, dirmap=dirmap)
    with rasterio.open(dem_path) as r:
        transform, crs = r.transform, r.crs
    rr, cc = snap_max_acc(np.asarray(acc), transform, gx, gy)
    sx, sy = transform * (cc + 0.5, rr + 0.5)
    catch = grid.catchment(x=sx, y=sy, fdir=fdir, dirmap=dirmap, xytype="coordinate")
    mask = np.asarray(catch).astype(bool)
    ws = polygonize(mask, transform, crs)
    ws.to_file(out("08", "watershed.gpkg"))
    km2 = mask.sum() * abs(transform.a * transform.e) / 1e6
    pd.DataFrame({"area_km2": [round(km2, 4)]}).to_csv(out("08", "watershed_area.csv"), index=False)
    out("08", "meta.json").write_text(json.dumps({"gauge_utm": [gx, gy], "snapped": [sx, sy],
                                                  "acc": float(np.asarray(acc)[rr, cc]), "cells": int(mask.sum())}))


def t09():
    dem_path = str(inp("09", "dem_10m_utm12n.tif"))
    px, py = gpd.GeoSeries([Point(-111.75966, 40.70695)], crs="EPSG:4269").to_crs(UTM).iloc[0].coords[0]
    with rasterio.open(dem_path) as r:
        a = r.read(1)
        tr, crs = r.transform, r.crs
    inv = ~tr
    c0, r0 = (int(v) for v in inv * (px, py))
    best, rc = -1e9, None
    for rr in range(r0 - 6, r0 + 7):
        for cc in range(c0 - 6, c0 + 7):
            cx, cy = tr * (cc + 0.5, rr + 0.5)
            if (cx - px) ** 2 + (cy - py) ** 2 <= 50 ** 2 and a[rr, cc] > best:
                best, rc = a[rr, cc], (rr, cc)
    ox, oy = tr * (rc[1] + 0.5, rc[0] + 0.5)
    with tempfile.TemporaryDirectory() as td:
        vs = f"{td}/vs.tif"
        subprocess.run(["gdal_viewshed", "-ox", repr(float(ox)), "-oy", repr(float(oy)), "-oz", "1.75", "-tz", "0",
                        "-md", "10000", "-cc", "0", "-vv", "1", "-iv", "0", "-ov", "0", dem_path, vs], check=True,
                       capture_output=True)
        with rasterio.open(vs) as v:
            vis = v.read(1) == 1
            vtr = v.transform
    rows, cols = np.indices(vis.shape)
    cx, cy = vtr * (cols + 0.5, rows + 0.5)
    vis &= (cx - ox) ** 2 + (cy - oy) ** 2 <= 10000 ** 2
    polygonize(vis, vtr, crs).to_file(out("09", "viewshed.gpkg"))
    km2 = vis.sum() * abs(vtr.a * vtr.e) / 1e6
    pd.DataFrame({"visible_km2": [round(km2, 4)]}).to_csv(out("09", "viewshed_area.csv"), index=False)
    out("09", "meta.json").write_text(json.dumps({"observer": [ox, oy], "elev": float(best), "cells": int(vis.sum())}))


def t10():
    s = open_schools(inp("10", "schools.geojson")).to_crs(UTM)
    c = gpd.read_file(inp("10", "county.gpkg")).to_crs(UTM).geometry.iloc[0]
    s = s[s.within(c)]
    xy = np.c_[s.geometry.x, s.geometry.y]
    d, _ = cKDTree(xy).query(xy, k=2)
    n, area = len(xy), c.area
    obs = d[:, 1].mean()
    exp = 0.5 / math.sqrt(n / area)
    se = 0.26136 / math.sqrt(n * n / area)
    pd.DataFrame({"observed_mean_m": [round(obs, 3)], "expected_mean_m": [round(exp, 3)],
                  "nn_ratio": [round(obs / exp, 5)], "z_score": [round((obs - exp) / se, 4)]}).to_csv(
        out("10", "ann.csv"), index=False)
    out("10", "meta.json").write_text(json.dumps({"n": n, "area_m2": area}))


def t11():
    import esda
    from libpysal.weights import Queen

    pts = gpd.read_parquet(inp("11", "address_points.parquet")).to_crs(UTM)
    t = gpd.read_file(inp("11", "tracts_2020.gpkg")).to_crs(UTM).reset_index(drop=True)
    j = gpd.sjoin(pts[["geometry"]], t[["geoid", "geometry"]], predicate="within")
    n = t.geoid.map(j.groupby("geoid").size()).fillna(0)
    y = (n / (t.area / 1e6)).values
    w = Queen.from_dataframe(t, use_index=False)
    w.transform = "r"
    mi = esda.Moran(y, w, permutations=0)
    pd.DataFrame({"morans_i": [round(mi.I, 6)], "z_score": [round(mi.z_norm, 4)]}).to_csv(
        out("11", "morans_i.csv"), index=False)
    out("11", "meta.json").write_text(json.dumps({"n": int(len(t)), "islands": list(map(int, w.islands))}))


def t12():
    d = TASKS / "12" / "inputs"
    with rasterio.open(d / "S2C_12TVL_20260730_B04.tif") as r:
        red = r.read(1).astype("float64")
        tr, crs, shp = r.transform, r.crs, r.shape
    with rasterio.open(d / "S2C_12TVL_20260730_B08.tif") as r:
        nir = r.read(1).astype("float64")
    with rasterio.open(d / "S2C_12TVL_20260730_SCL.tif") as r:
        scl20 = r.read(1)
        tr20 = r.transform
    rows, cols = np.indices(shp)
    cx, cy = tr * (cols + 0.5, rows + 0.5)
    c20, r20 = ~tr20 * (cx, cy)
    scl = scl20[np.floor(r20).astype(int), np.floor(c20).astype(int)]
    valid = np.isin(scl, [4, 5, 7]) & (red > 0) & (nir > 0)
    rr, nn = red * 1e-4 - 0.1, nir * 1e-4 - 0.1
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = (nn - rr) / (nn + rr)
    valid &= np.isfinite(ndvi)
    parks = gpd.read_file(d / "millcreek_parks.gpkg").to_crs(crs)
    res, counts = [], {}
    for _, p in parks.iterrows():
        m = rasterio.features.geometry_mask([p.geometry], shp, tr, invert=True) & valid
        counts[p.park_id] = int(m.sum())
        if m.sum() >= 10:
            res.append({"park_id": p.park_id, "mean_ndvi": round(float(ndvi[m].mean()), 4)})
    pd.DataFrame(res).to_csv(out("12", "park_ndvi.csv"), index=False)
    out("12", "meta.json").write_text(json.dumps(counts))


def t13():
    d = TASKS / "13" / "inputs"
    with rasterio.open(d / "nlcd_2001_land_cover.tif") as r:
        a01, tr, crs = r.read(1), r.transform, r.crs
    with rasterio.open(d / "nlcd_2021_land_cover.tif") as r:
        a21 = r.read(1)
        assert r.transform == tr
    c = gpd.read_file(d / "county.gpkg").to_crs(crs)
    inside = rasterio.features.geometry_mask(list(c.geometry), a01.shape, tr, invert=True)
    hit = inside & np.isin(a01, [41, 42, 43]) & np.isin(a21, [21, 22, 23, 24])
    acres = hit.sum() * 900 / ACRE
    pd.DataFrame({"acres": [round(acres, 2)]}).to_csv(out("13", "forest_to_developed.csv"), index=False)
    out("13", "meta.json").write_text(json.dumps({"cells": int(hit.sum()), "county_cells": int(inside.sum())}))


FUNCS = {k[1:]: v for k, v in globals().items() if re.fullmatch(r"t\d\d", k)}

if __name__ == "__main__":
    for tid in sys.argv[1:] or sorted(FUNCS):
        FUNCS[tid]()
        print("done", tid, flush=True)
