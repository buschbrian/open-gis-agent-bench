"""Build each task's frozen input folder from the SGID snapshots and raster clips.

Output: $GISBENCH_HOME/tasks/<id>/inputs/ plus a SHA-256 manifest for every file.
Run: pixi run --manifest-path env/pixi.toml python prepare_inputs.py
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import hashlib
import json
import pathlib
import shutil

import geopandas as gpd
import pandas as pd
from osgeo import gdal

gdal.UseExceptions()

DATA = P.DATA
SGID = DATA / "sgid"
RAS = DATA / "rasters"
TASKS = P.TASKS
UTM = "EPSG:26912"

SCHOOL_FIELDS = [
    "schoolname", "schoollevel", "schooltype", "charterschool", "privateschool",
    "onlineschool", "dateclosed", "city", "geometry",
]
STEEP_MUNIS = ["Millcreek", "Holladay", "Cottonwood Heights", "Emigration Canyon", "Alta", "Brighton"]
DEM_UTM_BOUNDS = (420000, 4480000, 460000, 4519000)


def sgid(name):
    return gpd.read_parquet(SGID / f"{name}.parquet")


def county():
    return sgid("county_boundaries")[["name", "geometry"]]


def munis():
    m = sgid("municipal_boundaries")[["name", "geometry"]]
    return m.rename(columns={"name": "municipality"})


def tracts():
    t = sgid("census_tracts_2020")[["geoid20", "namelsad20", "aland20", "awater20", "geometry"]]
    return t.rename(columns={"geoid20": "geoid"})


def schools():
    s = sgid("schools_prek_to_12")[SCHOOL_FIELDS].copy()
    s["dateclosed"] = s["dateclosed"].astype(str).replace({"NaT": "", "None": ""})
    return s


def address_points(cols=("utaddptid", "fulladd", "addnum", "prefixdir", "streetname", "streettype",
                         "suffixdir", "city", "zipcode", "pttype")):
    return sgid("address_points")[list(cols) + ["geometry"]]


def dem_utm(path):
    gdal.Warp(
        str(path), str(RAS / "dem_3dep13_n41w112_clip.tif"), dstSRS=UTM, xRes=10, yRes=10,
        outputBounds=DEM_UTM_BOUNDS, resampleAlg="bilinear", dstNodata=-9999,
        creationOptions=["COMPRESS=DEFLATE", "TILED=YES"],
    )


def t00(d):
    sgid("fire_stations")[["xid", "name", "address", "geometry"]].rename(columns={"xid": "station_id"}).to_file(
        d / "fire_stations.gpkg")
    munis().to_file(d / "municipalities.gpkg")


def t01(d):
    address_points().to_crs("EPSG:4326").to_parquet(d / "address_points.parquet")
    munis().to_file(d / "municipalities.gpkg")
    county().to_file(d / "county.gpkg")


def t02(d):
    st = sgid("fire_stations")[["xid", "name", "address"]].rename(columns={"xid": "station_id"})
    st.to_csv(d / "fire_stations.csv", index=False)
    address_points().to_parquet(d / "address_points.parquet")


def t03(d):
    schools().to_file(d / "schools.gpkg")
    tracts().to_file(d / "tracts_2020.gpkg")


def t04(d):
    lo = sgid("land_ownership")[["owner", "agency", "admin", "desig", "county", "gis_acres", "geometry"]]
    lo.to_crs("EPSG:4326").to_file(d / "land_ownership.gpkg")
    county().to_file(d / "county.gpkg")


def t05(d):
    p = sgid("parcels_lir_millcreek")[["parcel_id", "serial_num", "parcel_add", "parcel_city", "parcel_acres",
                                       "prop_class", "geometry"]]
    p.to_file(d / "parcels_lir.gpkg")
    f = sgid("quaternary_faults")[["faultnum", "faultzone", "faultname", "sectionname", "strandname",
                                   "mappedscale", "faultclass", "faultage", "geometry"]]
    f.to_crs("EPSG:4326").to_file(d / "quaternary_faults.geojson", driver="GeoJSON")
    munis().query("municipality == 'Millcreek'").to_file(d / "millcreek_boundary.gpkg")


def t06(d):
    tracts().to_file(d / "tracts_2020.gpkg")
    parks = sgid("parks_local")[["name", "city", "type", "status", "acres", "geometry"]]
    parks.to_file(d / "parks_local.gpkg")


def t07(d):
    gdal.Translate(str(d / "USGS_13_n41w112_clip.tif"), str(RAS / "dem_3dep13_n41w112_clip.tif"),
                   creationOptions=["COMPRESS=DEFLATE", "TILED=YES"])
    munis()[munis().municipality.isin(STEEP_MUNIS)].to_file(d / "municipalities.gpkg")


def t08(d):
    dem_utm(d / "dem_10m_utm12n.tif")
    g = sgid("stream_gauges_nhd").query("guageid == 'BCTU1'").to_crs("EPSG:4326")
    pd.DataFrame({
        "gauge_id": g.guageid, "gauge_name": g.guagename,
        "latitude": g.geometry.y.round(6), "longitude": g.geometry.x.round(6),
    }).to_csv(d / "gauge.csv", index=False)
    s = sgid("streams_nhd")
    keep = [c for c in ["gnis_name", "fcode", "reachcode", "geometry"] if c in s.columns]
    s[keep].to_file(d / "streams_nhd.gpkg")


def t09(d):
    dem_utm(d / "dem_10m_utm12n.tif")


def t10(d):
    schools().to_crs("EPSG:4326").to_file(d / "schools.geojson", driver="GeoJSON")
    county().to_file(d / "county.gpkg")


def t11(d):
    address_points(cols=("utaddptid", "city", "zipcode", "pttype")).to_parquet(d / "address_points.parquet")
    tracts().to_file(d / "tracts_2020.gpkg")


def t12(d):
    for b in ["B04", "B08", "SCL"]:
        shutil.copy(RAS / f"s2_{b}.tif", d / f"S2C_12TVL_20260730_{b}.tif")
    shutil.copy(RAS / "s2_item.json", d / "S2C_T12TVL_20260730T181809_L2A.json")
    m = munis().query("municipality == 'Millcreek'")
    parks = sgid("parks_local")
    parks = parks[parks.representative_point().within(m.geometry.iloc[0])].copy()
    parks = parks.sort_values(["name", "xid"]).reset_index(drop=True)
    parks.insert(0, "park_id", [f"P{i + 1:02d}" for i in range(len(parks))])
    parks[["park_id", "name", "type", "acres", "geometry"]].to_file(d / "millcreek_parks.gpkg")


def t13(d):
    for y in (2001, 2021):
        shutil.copy(RAS / f"nlcd_{y}_land_cover.tif", d / f"nlcd_{y}_land_cover.tif")
    county().to_file(d / "county.gpkg")


BUILDERS = {k[1:]: v for k, v in globals().items() if k.startswith("t") and k[1:].isdigit()}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(only=None):
    manifest = {}
    for tid, fn in sorted(BUILDERS.items()):
        if only and tid not in only:
            continue
        d = TASKS / tid / "inputs"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        fn(d)
        manifest[tid] = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted(d.iterdir())}
        print(tid, list(manifest[tid]))
    mpath = TASKS / "inputs_manifest.json"
    old = json.loads(mpath.read_text()) if mpath.exists() else {}
    old.update(manifest)
    mpath.write_text(json.dumps(old, indent=2))


if __name__ == "__main__":
    import sys

    main(set(sys.argv[1:]) or None)
