import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import duckdb, csv
con = duckdb.connect(); con.execute("LOAD spatial")
B = str(P.TASKS / "03" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "03") + "/schools_per_tract.csv"
con.execute(f"""create table s as select fid, geom g from ST_Read('{B}schools.gpkg')
  where dateclosed is null and coalesce(upper(onlineschool),'') not in ('Y','YES','TRUE')""")
con.execute(f"create table t as select geoid, geom g from ST_Read('{B}tracts_2020.gpkg')")
con.execute("create table j as select s.fid, t.geoid from s join t on ST_Intersects(s.g,t.g)")
print("schools kept", con.execute("select count(*) from s").fetchone(), "assigned", con.execute("select count(distinct fid) from j").fetchone(),
      "multi", con.execute("select count(*) from (select fid from j group by fid having count(*)>1)").fetchone())
rows = con.execute("select t.geoid, count(distinct j.fid) from t left join j using(geoid) group by 1 order by 1").fetchall()
with open(OUT,"w",newline="") as f:
    w=csv.writer(f); w.writerow(["geoid","schools"]); w.writerows(rows)
print(len(rows), sum(r[1] for r in rows))
