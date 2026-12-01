# Land by managing agency in Salt Lake County

How many acres does each land-managing agency hold inside Salt Lake County?

Inputs: `inputs/land_ownership.gpkg` (statewide ownership polygons) and `inputs/county.gpkg`.

Deliverable: `output/agency_acres.csv` with columns `agency,acres`.
- Use the `agency` values exactly as they appear in the data.
- `acres` is the ground area of each agency's land that lies inside the county boundary, in US acres.
- Include one row for each agency that has any land inside the county.
