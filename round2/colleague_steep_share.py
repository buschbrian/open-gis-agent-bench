# steep_share.py - share of each municipality steeper than 30 degrees (from a colleague)
import subprocess

import geopandas as gpd
import pandas as pd
import rasterio
from rasterio.mask import mask

subprocess.run(["gdalwarp", "-overwrite", "-t_srs", "EPSG:26912", "-tr", "30", "30", "-r", "bilinear",
                "inputs/USGS_13_n41w112_clip.tif", "dem_utm.tif"], check=True)
subprocess.run(["gdaldem", "slope", "-p", "dem_utm.tif", "slope.tif"], check=True)

munis = gpd.read_file("inputs/municipalities.gpkg").to_crs(26912)
rows = []
with rasterio.open("slope.tif") as src:
    for _, m in munis.iterrows():
        data, _ = mask(src, [m.geometry.envelope], crop=True, filled=False)
        v = data[0].compressed()
        rows.append((m.municipality, round(100 * (v > 30).mean(), 2)))

pd.DataFrame(rows, columns=["municipality", "pct_steep"]).to_csv("steep_share_colleague.csv", index=False)
