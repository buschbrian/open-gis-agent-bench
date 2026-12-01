# Address points by municipality

I need a count of address points by municipality for Salt Lake County, plus the number that fall in unincorporated county. The counts should come from which municipal boundary each point actually falls in.

Inputs: `inputs/address_points.parquet` (GeoParquet), `inputs/municipalities.gpkg` and `inputs/county.gpkg`.

Deliverable: `output/address_counts.csv` with columns `municipality,address_points`.
- Include one row for every municipality in `municipalities.gpkg`, using its `municipality` names.
- Add one row named `UNINCORPORATED` for points inside the county boundary but outside every municipality.
- Don't count points that fall outside the county boundary.
