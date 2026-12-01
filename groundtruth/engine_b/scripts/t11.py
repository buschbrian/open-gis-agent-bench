import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import numpy as np, csv, duckdb, shapely
from shapely import STRtree
B = str(P.TASKS / "11" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "11") + "/morans_i.csv"
con = duckdb.connect(); con.execute("LOAD spatial")
print(con.execute(f"select typeof(geometry) from read_parquet('{B}address_points.parquet') limit 1").fetchone())
con.execute(f"create table T as select geoid, geom g from ST_Read('{B}tracts_2020.gpkg') order by geoid")
con.execute(f"create table P as select geometry g from read_parquet('{B}address_points.parquet')")
tg = con.execute("select typeof(g) from T limit 1").fetchone()[0]; pg = con.execute("select typeof(g) from P limit 1").fetchone()[0]
pexpr = "P.g" if tg == pg else "ST_Transform(P.g,'EPSG:4326','EPSG:26912',always_xy:=true)"
print(tg, pg, pexpr)
cnt = dict(con.execute(f"select T.geoid, count(*) from T join P on ST_Intersects(T.g, {pexpr}) group by 1").fetchall())
print("assigned", sum(cnt.values()), "of", con.execute("select count(*) from P").fetchone())
rows = con.execute("select geoid, ST_AsWKB(g) from T order by geoid").fetchall()
ids = [r[0] for r in rows]; polys = [shapely.from_wkb(r[1]) for r in rows]
n = len(ids)
y = np.array([cnt.get(i, 0) / (p.area / 1e6) for i, p in zip(ids, polys)])
tree = STRtree(polys); W = np.zeros((n, n))
bnd = [p.boundary for p in polys]
for i in range(n):
    for j in tree.query(polys[i]):
        if j != i and bnd[i].intersects(bnd[j]): W[i, j] = 1
islands = int((W.sum(1) == 0).sum()); print("tracts", n, "islands", islands, "mean nbrs", W.sum(1).mean())
rs = W.sum(1, keepdims=True); Wr = np.divide(W, rs, out=np.zeros_like(W), where=rs > 0)
z = y - y.mean()
S0 = Wr.sum(); S1 = 0.5 * ((Wr + Wr.T) ** 2).sum(); S2 = ((Wr.sum(0) + Wr.sum(1)) ** 2).sum()
I = (n / S0) * (z @ Wr @ z) / (z @ z)
EI = -1 / (n - 1)
V = (n * n * S1 - n * S2 + 3 * S0 ** 2) / ((n * n - 1) * S0 ** 2) - EI ** 2
zs = (I - EI) / np.sqrt(V); print(I, EI, V, zs)
with open(OUT, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["morans_i", "z_score"]); w.writerow([round(I, 6), round(zs, 4)])
