# Millcreek parcels near Quaternary faults

Which parcels in Millcreek have any part within 500 feet of a mapped Quaternary fault trace?

Inputs: `inputs/parcels_lir.gpkg` (Salt Lake County parcels in and around Millcreek), `inputs/quaternary_faults.geojson` (Utah Geological Survey fault traces) and `inputs/millcreek_boundary.gpkg`.

- A parcel is in Millcreek when its centroid falls inside the Millcreek boundary.
- Measure the straight-line distance from the parcel polygon to the nearest fault line.

Deliverable: `output/parcels_near_faults.csv` with a single column, `parcel_id`, listing each qualifying parcel once.
