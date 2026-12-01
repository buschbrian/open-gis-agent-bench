# Schools per census tract

For each 2020 census tract in Salt Lake County, how many school records are there?

Inputs: `inputs/schools.gpkg` and `inputs/tracts_2020.gpkg`.

Which records to count:
- Leave out any record with a closed date (`dateclosed`) and any record flagged online (`onlineschool` = `Y`).
- Count every other record in the layer as a school, whatever its level, type or name. That includes pre-K, charter, private and placeholder records. Don't apply any other filter.
- Assign each school by the tract polygon it sits in, not by any city or address field.

Deliverable: `output/schools_per_tract.csv` with columns `geoid,schools`. Include one row for every tract in `tracts_2020.gpkg`, with 0 where a tract has no school.
