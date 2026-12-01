# Steep ground by municipality

Using the USGS 3DEP 1/3 arc-second DEM, what percentage of each of these municipalities is steeper than 30 degrees?

Inputs: `inputs/USGS_13_n41w112_clip.tif` (a clip of The National Map's 1/3 arc-second tile n41w112, in its native NAD83 geographic coordinates) and `inputs/municipalities.gpkg` (six municipalities on the east side of the valley).

- Slope is the true ground slope in degrees, computed at about 10 m resolution.
- A cell belongs to a municipality when its centre falls inside the boundary.

Deliverable: `output/steep_share.csv` with columns `municipality,pct_steep`. `pct_steep` runs from 0 to 100. Include one row per municipality.
