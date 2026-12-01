# Viewshed from Grandeur Peak

What can you see from the summit of Grandeur Peak? I want a viewshed out to 10 km.

Input: `inputs/dem_10m_utm12n.tif` (10 m DEM, NAD83 / UTM 12N).

- The summit is at latitude 40.70695, longitude -111.75966 (NAD83). Put the observer on the highest DEM cell within 50 m of that point.
- The observer's eye is 1.75 m above the ground, and targets are on the ground surface.
- Use a 10 km radius, and ignore Earth curvature and refraction.

Deliverables:
- `output/viewshed.gpkg`: the visible area as polygons in EPSG:26912.
- `output/viewshed_area.csv`: a single column, `visible_km2`, with one row.
