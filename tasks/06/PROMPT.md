# Tract area within half a mile of a park

For each census tract in Salt Lake County, what share of the tract's area lies within half a mile of a local park?

Inputs: `inputs/tracts_2020.gpkg` and `inputs/parks_local.gpkg` (park polygons).

- Measure straight-line distance from the park polygon, so land inside a park counts as within.
- Any park in the layer counts, including parks outside the tract.

Deliverable: `output/tract_park_access.csv` with columns `geoid,pct_within`. `pct_within` runs from 0 to 100. Include one row for every tract.
