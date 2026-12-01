# Watershed above the Big Cottonwood Creek gauge

Delineate the watershed that drains to the Big Cottonwood Creek stream gauge near the canyon mouth, and tell me its area.

Inputs: `inputs/dem_10m_utm12n.tif` (10 m DEM, NAD83 / UTM 12N), `inputs/gauge.csv` (gauge location in latitude and longitude) and `inputs/streams_nhd.gpkg`.

- Use D8 flow directions on a DEM whose depressions have been filled.
- Snap the gauge to the cell with the highest flow accumulation within 100 m of it.

Deliverables:
- `output/watershed.gpkg`: one polygon layer in EPSG:26912 holding the watershed.
- `output/watershed_area.csv`: a single column, `area_km2`, with one row.
