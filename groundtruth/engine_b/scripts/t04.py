import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import duckdb, csv
con = duckdb.connect(); con.execute("LOAD spatial")
B = str(P.TASKS / "04" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "04") + "/agency_acres.csv"
con.execute(f"""create table L as select fid, agency,
  ST_MakeValid(ST_Transform(geom,'EPSG:4326','EPSG:26912',always_xy:=true)) g from ST_Read('{B}land_ownership.gpkg')""")
con.execute(f"create table C as select ST_MakeValid(geom) g from ST_Read('{B}county.gpkg')")
con.execute("""create table I as select L.fid, L.agency, ST_Intersection(L.g, C.g) g from L, C where ST_Intersects(L.g, C.g)""")
print(con.execute("select count(*), count(agency), count(distinct agency) from I").fetchone())
rows = con.execute("""select agency, sum(ST_Area(g))/4046.8564224 a from I where not ST_IsEmpty(g) group by 1 having sum(ST_Area(g))>0 order by 1""").fetchall()
uni = con.execute("""select agency, ST_Area(ST_Union_Agg(g))/4046.8564224 from I group by 1 order by 1""").fetchall()
for (a,x),(b,y) in zip(rows,uni):
    if abs(x-y)>0.01: print("overlap within agency", a, x, y)
print("county acres", con.execute("select ST_Area(g)/4046.8564224 from C").fetchone(), "sum", sum(r[1] for r in rows))
with open(OUT,"w",newline="") as f:
    w=csv.writer(f); w.writerow(["agency","acres"]); w.writerows((a if a is not None else "", round(x,3)) for a,x in rows)
for r in rows: print(r)
