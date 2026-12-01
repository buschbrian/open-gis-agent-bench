import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import duckdb, csv
con = duckdb.connect(); con.execute("LOAD spatial")
B = str(P.TASKS / "05" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "05") + "/parcels_near_faults.csv"
con.execute(f"create table P as select parcel_id, geom g from ST_Read('{B}parcels_lir.gpkg')")
con.execute(f"create table M as select geom g from ST_Read('{B}millcreek_boundary.gpkg')")
con.execute(f"create table F as select ST_Transform(geom,'EPSG:4326','EPSG:26912',always_xy:=true) g from ST_Read('{B}quaternary_faults.geojson')")
print(con.execute("select count(*), count(distinct parcel_id), count(*) filter (where parcel_id is null) from P").fetchone())
con.execute("create table PM as select P.* from P, M where ST_Intersects(ST_Centroid(P.g), M.g)")
print("in millcreek", con.execute("select count(*) from PM").fetchone())
print("fault extent", con.execute("select ST_AsText(ST_Extent(ST_Union_Agg(g))) from F").fetchone() if False else con.execute("select min(ST_XMin(g)),max(ST_XMax(g)) from F").fetchone())
rows = con.execute("""select distinct PM.parcel_id from PM join F on ST_DWithin(PM.g, F.g, 152.4) order by 1""").fetchall()
print(len(rows))
with open(OUT,"w",newline="") as f:
    w=csv.writer(f); w.writerow(["parcel_id"]); w.writerows(rows)
