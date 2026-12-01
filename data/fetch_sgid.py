"""Snapshot the Open SGID layers the tasks use to GeoParquet, once.

Open SGID's login is UGRC's public read-only one (github.com/agrc/open-sgid).
Run: pixi run --manifest-path env/pixi.toml python fetch_sgid.py
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import datetime as dt
import json
import pathlib
import sys

import geopandas as gpd
import pandas as pd
import psycopg
import shapely

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else str(P.DATA / "sgid"))
SLCO = "(select shape from boundaries.county_boundaries where name = 'SALT LAKE')"
MILLCREEK = "(select shape from boundaries.municipal_boundaries where name = 'Millcreek')"
DEM_BOX = "ST_MakeEnvelope(418000, 4478000, 454000, 4512000, 26912)"

LAYERS = {
    "county_boundaries": f"select * from boundaries.county_boundaries where name = 'SALT LAKE'",
    "municipal_boundaries": "select * from boundaries.municipal_boundaries where countynbr = '18'",
    "address_points": "select * from location.address_points where countyid = '49035'",
    "fire_stations": "select * from society.fire_stations where county ilike 'salt lake%'",
    "schools_prek_to_12": f"select s.* from society.schools_prek_to_12 s where ST_Intersects(s.shape, {SLCO})",
    "census_tracts_2020": "select * from demographic.census_tracts_2020 where countyfp20 = '035'",
    "land_ownership": f"select l.* from cadastre.land_ownership l where ST_Intersects(l.shape, {SLCO})",
    "parcels_lir_millcreek": (
        "with m as materialized (select ST_Buffer(shape, 200) as g from boundaries.municipal_boundaries "
        "where name = 'Millcreek') select p.* from cadastre.salt_lake_county_parcels_lir p, m "
        "where p.shape && m.g and ST_Intersects(p.shape, m.g)"
    ),
    "quaternary_faults": f"select f.* from geoscience.quaternary_faults f where ST_Intersects(f.shape, {SLCO})",
    "parks_local": f"select p.* from recreation.parks_local p where ST_Intersects(p.shape, {SLCO})",
    "stream_gauges_nhd": f"select g.* from water.stream_gauges_nhd g where ST_Intersects(g.shape, {DEM_BOX})",
    "streams_nhd": f"select s.* from water.streams_nhd s where ST_Intersects(s.shape, {DEM_BOX})",
}


def snapshot(con, name, sql):
    cur = con.execute(f"select q.*, ST_AsBinary(q.shape) as _wkb from ({sql}) q")
    cols = [d.name for d in cur.description]
    df = pd.DataFrame(cur.fetchall(), columns=cols)
    geom = shapely.from_wkb([bytes(b) for b in df.pop("_wkb")])
    df = df.drop(columns=["shape"])
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].map(lambda v: str(v) if v is not None and not isinstance(v, (str, int, float)) else v)
    return gpd.GeoDataFrame(df, geometry=geom, crs="EPSG:26912")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    con = psycopg.connect(
        host="opensgid.ugrc.utah.gov", dbname="opensgid", user="agrc", password="agrc", connect_timeout=30
    )
    log = {"snapshot_date": dt.date.today().isoformat(), "layers": {}}
    old = OUT / "snapshot.json"
    if old.exists():
        log = json.loads(old.read_text())
    for name, sql in LAYERS.items():
        if (OUT / f"{name}.parquet").exists() and name in log["layers"]:
            continue
        gdf = snapshot(con, name, sql)
        path = OUT / f"{name}.parquet"
        gdf.to_parquet(path)
        log["layers"][name] = {"rows": len(gdf), "sql": sql}
        print(name, len(gdf), flush=True)
        (OUT / "snapshot.json").write_text(json.dumps(log, indent=2))
    (OUT / "snapshot.json").write_text(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
