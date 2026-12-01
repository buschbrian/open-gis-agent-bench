import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import duckdb, csv
con = duckdb.connect(); con.execute("LOAD spatial")
B = str(P.TASKS / "01" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "01") + "/address_counts.csv"
con.execute(f"""create table pts as select row_number() over () pid,
  ST_Transform(geometry,'EPSG:4326','EPSG:26912',always_xy:=true) g
  from read_parquet('{B}address_points.parquet')""")
con.execute(f"create table muni as select municipality m, geom g from ST_Read('{B}municipalities.gpkg')")
con.execute(f"create table cty as select geom g from ST_Read('{B}county.gpkg')")
con.execute("""create table j as select p.pid, m.m from pts p join muni m on ST_Intersects(p.g, m.g)""")
print("dup matches:", con.execute("select count(*) from (select pid from j group by pid having count(*)>1)").fetchone())
con.execute("create table incty as select pid from pts p join cty c on ST_Intersects(p.g,c.g)")
print("in county", con.execute("select count(*) from incty").fetchone(), "total", con.execute("select count(*) from pts").fetchone())
print("muni pts outside county", con.execute("select count(distinct pid) from j where pid not in (select pid from incty)").fetchone())
rows = con.execute("""
 select m.m municipality, count(distinct j.pid) n from muni m left join j on j.m=m.m
   group by m.m
 union all
 select 'UNINCORPORATED', count(*) from incty where pid not in (select pid from j)
 order by 1""").fetchall()
with open(OUT,"w",newline="") as f:
    w=csv.writer(f); w.writerow(["municipality","address_points"]); w.writerows(rows)
print(rows, sum(r[1] for r in rows))
