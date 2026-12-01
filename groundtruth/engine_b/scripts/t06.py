import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import duckdb, csv
con = duckdb.connect(); con.execute("LOAD spatial")
B = str(P.TASKS / "06" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "06") + "/tract_park_access.csv"
D = 804.672  # half mile in metres
con.execute(f"create table T as select geoid, ST_MakeValid(geom) g from ST_Read('{B}tracts_2020.gpkg')")
con.execute(f"create table K as select ST_MakeValid(geom) g from ST_Read('{B}parks_local.gpkg') where geom is not null")
con.execute(f"create table U as select ST_Union_Agg(ST_Buffer(g, {D}, 64)) g from K")
rows = con.execute("""select T.geoid, 100.0*ST_Area(ST_Intersection(T.g, U.g))/ST_Area(T.g) from T, U order by 1""").fetchall()
with open(OUT,"w",newline="") as f:
    w=csv.writer(f); w.writerow(["geoid","pct_within"]); w.writerows((g, round(p,4)) for g,p in rows)
print(len(rows), min(r[1] for r in rows), max(r[1] for r in rows), sum(r[1] for r in rows)/len(rows))
