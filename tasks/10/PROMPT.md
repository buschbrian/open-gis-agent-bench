# Are schools clustered? Average nearest neighbor

Are Salt Lake County's school records clustered or dispersed? Run an average nearest neighbor analysis.

Inputs: `inputs/schools.geojson` and `inputs/county.gpkg`.

- Use the school records that fall inside the county boundary. Leave out any record with a closed date (`dateclosed`) and any record flagged online (`onlineschool` = `Y`). Count every other record as a school, whatever its level, type or name. Don't apply any other filter. Records that share a location stay in as separate points, so their nearest-neighbour distance is 0.
- The study area is the county polygon's area. Use straight-line distances.
- Compute the statistics the way ArcGIS Pro's Average Nearest Neighbor tool does.

Deliverable: `output/ann.csv` with columns `observed_mean_m,expected_mean_m,nn_ratio,z_score` and one row.
