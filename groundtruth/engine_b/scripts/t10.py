import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import numpy as np, csv, duckdb, shapely
from scipy.spatial import cKDTree
from pyproj import Transformer
B = str(P.TASKS / "10" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "10") + "/ann.csv"
con = duckdb.connect(); con.execute("LOAD spatial")
df = con.execute(f"""select ST_X(geom) x, ST_Y(geom) y from ST_Read('{B}schools.geojson')
  where dateclosed is null and coalesce(upper(onlineschool),'') not in ('Y','YES','TRUE')""").fetchdf()
print("open in-person", len(df), con.execute(f"select typeof(geom) from ST_Read('{B}schools.geojson') limit 1").fetchone())
x, y = Transformer.from_crs(4326, 26912, always_xy=True).transform(df.x.values, df.y.values)
cty = shapely.from_wkb(con.execute(f"select ST_AsWKB(geom) from ST_Read('{B}county.gpkg')").fetchone()[0])
A = cty.area
inside = shapely.contains_xy(cty, x, y); print("inside", inside.sum(), "of", len(x))
P = np.column_stack([x[inside], y[inside]]); n = len(P)
dist, _ = cKDTree(P).query(P, k=2); obs = dist[:, 1].mean()
exp = 0.5 / np.sqrt(n / A); se = 0.26136 / np.sqrt(n * n / A)
print(n, A, obs, exp, obs / exp, (obs - exp) / se)
with open(OUT, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["observed_mean_m","expected_mean_m","nn_ratio","z_score"])
    w.writerow([round(obs,3), round(exp,3), round(obs/exp,5), round((obs-exp)/se,4)])
