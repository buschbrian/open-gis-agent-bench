# Big Cottonwood Creek: drainage area, hypsometry and longest flow path

I'm writing up the Big Cottonwood Creek drainage above the stream gauge at the canyon mouth. I need three things:
- its drainage area;
- how that area breaks down by elevation;
- its longest flow path: how long it is and where it starts.

Inputs: `inputs/dem_10m_utm12n.tif` (10 m DEM, NAD83 / UTM 12N), `inputs/gauge.csv` (the gauge's latitude and longitude) and `inputs/streams_nhd.gpkg`.

Deliverables:
- `output/watershed.gpkg`: the drainage area as a polygon layer in EPSG:26912.
- `output/hypsometry.csv` with columns `band_min_m,band_max_m,pct_area`. Use 100 m elevation bands with edges at whole hundreds of metres (1500 to 1600, 1600 to 1700, and so on), covering the watershed's full elevation range. `pct_area` is that band's share of the watershed's area, from 0 to 100.
- `output/longest_flow_path.gpkg`: the longest flow path as a line in EPSG:26912.
- `output/summary.csv` with columns `area_km2,longest_flow_path_km,source_x,source_y` and one row. The source is where the longest flow path starts, in EPSG:26912 metres.
- `output/ASSUMPTIONS.md`, saying briefly how you handled the gauge location, sinks and flow routing.
