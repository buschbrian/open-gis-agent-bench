# These steep-slope numbers look wrong

A colleague wrote `inputs/steep_share.py` to work out what share of six east-side municipalities is steeper than 30 degrees. Its output is `inputs/steep_share_colleague.csv`. The numbers look far too high to me: Alta at 72% steeper than 30 degrees doesn't match what I know of the terrain.

The script used `inputs/USGS_13_n41w112_clip.tif` (a clip of The National Map's 1/3 arc-second tile n41w112, in its native NAD83 geographic coordinates) and `inputs/municipalities.gpkg`.

Please find what's wrong with the method, then produce correct numbers.
- "Steeper than 30 degrees" means true ground slope in degrees, at the DEM's resolution of about 10 m.
- A cell belongs to a municipality when its centre falls inside the municipality's boundary.

Deliverables:
- `output/steep_share.csv` with columns `municipality,pct_steep` (0 to 100) and one row per municipality.
- `output/FIXES.md`, listing each problem you found in the colleague's method and how it affected the numbers.
