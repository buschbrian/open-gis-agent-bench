# Fire stations per municipality (warm-up)

How many fire stations are in each Salt Lake County municipality?

Inputs: `inputs/fire_stations.gpkg` (station points) and `inputs/municipalities.gpkg`.

Deliverable: `output/stations_per_municipality.csv` with columns `municipality,stations`. Include one row for every municipality in `municipalities.gpkg`, using its `municipality` names, with 0 where a municipality has no station. Assign stations by the boundary they fall in.
