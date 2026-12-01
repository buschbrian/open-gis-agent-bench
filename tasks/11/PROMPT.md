# Is address density spatially autocorrelated across tracts?

Is address-point density spatially autocorrelated across Salt Lake County's census tracts? Give me global Moran's I.

Inputs: `inputs/address_points.parquet` (GeoParquet) and `inputs/tracts_2020.gpkg`.

- Density is the number of address points in a tract per square kilometre of that tract polygon's area. Assign points by location.
- Use queen contiguity with row-standardized weights, and report the z-score under the normality assumption.
- Include every tract, even ones with no points.

Deliverable: `output/morans_i.csv` with columns `morans_i,z_score` and one row.
