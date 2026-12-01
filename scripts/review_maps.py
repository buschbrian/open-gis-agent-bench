"""One small map per task for reviewing ground truth. Uses its own uv environment, not the agents' toolkit.

uv run --with geopandas --with matplotlib --with rasterio --with pyarrow python review_maps.py
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import pathlib

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import rasterio
from rasterio.plot import show

ROOT = pathlib.Path(__file__).resolve().parents[1]
GT = ROOT / "groundtruth"
OUT = ROOT / "review" / "maps"
IN = P.TASKS
UTM = 26912


def fig():
    f, ax = plt.subplots(figsize=(6, 6), dpi=110)
    ax.set_axis_off()
    return f, ax


def save(f, name, title):
    f.axes[0].set_title(title, fontsize=10, loc="left")
    f.tight_layout()
    f.savefig(OUT / f"{name}.png")
    plt.close(f)


def choropleth(tid, poly, key, csv, col, title):
    g = gpd.read_file(IN / tid / "inputs" / poly).to_crs(UTM)
    v = pd.read_csv(GT / tid / csv, dtype={key: str})
    g = g.merge(v, left_on=key, right_on=key, how="left")
    f, ax = fig()
    g.plot(column=col, ax=ax, legend=True, cmap="viridis", edgecolor="white", linewidth=0.2,
           legend_kwds={"shrink": 0.6})
    save(f, tid, title)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    choropleth("01", "municipalities.gpkg", "municipality", "address_counts.csv", "address_points",
               "01 Address points by municipality (unincorporated not shown)")
    st = pd.read_csv(GT / "02" / "geocoded_stations.csv")
    m = gpd.read_file(IN / "01" / "inputs" / "municipalities.gpkg").to_crs(UTM)
    f, ax = fig()
    m.boundary.plot(ax=ax, color="0.7", linewidth=0.4)
    s = st[st.matched == "Y"]
    ax.scatter(s.x, s.y, s=10, color="crimson")
    save(f, "02", f"02 Geocoded fire stations: {len(s)} matched of {len(st)}")
    choropleth("03", "tracts_2020.gpkg", "geoid", "schools_per_tract.csv", "schools", "03 Open in-person schools per tract")
    lo = gpd.read_file(IN / "04" / "inputs" / "land_ownership.gpkg").to_crs(UTM)
    c = gpd.read_file(IN / "04" / "inputs" / "county.gpkg").to_crs(UTM)
    f, ax = fig()
    gpd.clip(lo, c).plot(column="agency", ax=ax, legend=True, cmap="tab10", legend_kwds={"fontsize": 7})
    c.boundary.plot(ax=ax, color="k", linewidth=0.6)
    save(f, "04", "04 Land by managing agency, clipped to the county")
    p = gpd.read_file(IN / "05" / "inputs" / "parcels_lir.gpkg").to_crs(UTM)
    ids = set(pd.read_csv(GT / "05" / "parcels_near_faults.csv", dtype=str).parcel_id)
    fl = gpd.read_file(IN / "05" / "inputs" / "quaternary_faults.geojson").to_crs(UTM)
    mb = gpd.read_file(IN / "05" / "inputs" / "millcreek_boundary.gpkg").to_crs(UTM)
    f, ax = fig()
    p.plot(ax=ax, color="0.9", linewidth=0)
    p[p.parcel_id.astype(str).isin(ids)].plot(ax=ax, color="crimson", linewidth=0)
    gpd.clip(fl, mb.buffer(1000)).plot(ax=ax, color="k", linewidth=0.8)
    mb.boundary.plot(ax=ax, color="steelblue", linewidth=0.8)
    save(f, "05", f"05 Millcreek parcels within 500 ft of a Quaternary fault: {len(ids)}")
    choropleth("06", "tracts_2020.gpkg", "geoid", "tract_park_access.csv", "pct_within",
               "06 Percent of tract area within half a mile of a park")
    choropleth("07", "municipalities.gpkg", "municipality", "steep_share.csv", "pct_steep",
               "07 Percent of area steeper than 30 degrees")
    for tid, gp, title in [("08", "watershed.gpkg", "08 Watershed above the Big Cottonwood gauge"),
                           ("09", "viewshed.gpkg", "09 Visible from Grandeur Peak, 10 km")]:
        with rasterio.open(IN / tid / "inputs" / "dem_10m_utm12n.tif") as r:
            f, ax = fig()
            show(r.read(1, out_shape=(r.height // 8, r.width // 8), masked=True), ax=ax, cmap="Greys_r",
                 transform=r.transform * r.transform.scale(8, 8))
        gpd.read_file(GT / tid / gp).plot(ax=ax, color="tab:orange", alpha=0.6)
        a = pd.read_csv(next((GT / tid).glob("*_area.csv"))).iloc[0, 0]
        save(f, tid, f"{title}: {a:.2f} km2")
    parks = gpd.read_file(IN / "12" / "inputs" / "millcreek_parks.gpkg").to_crs(UTM)
    nd = pd.read_csv(GT / "12" / "park_ndvi.csv")
    f, ax = fig()
    mb.boundary.plot(ax=ax, color="0.6", linewidth=0.6)
    parks.merge(nd, on="park_id", how="left").plot(column="mean_ndvi", ax=ax, legend=True, cmap="YlGn",
                                                    missing_kwds={"color": "0.8"}, legend_kwds={"shrink": 0.6})
    save(f, "12", "12 Mean NDVI per Millcreek park, 2026-07-30 (grey: under 10 valid pixels)")
    print("maps in", OUT)


if __name__ == "__main__":
    main()
