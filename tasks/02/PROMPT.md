# Geocode fire stations against the county's address points

I have a list of Salt Lake County fire stations with street addresses. I want them placed using the county's own address points, not a web geocoder.

Inputs: `inputs/fire_stations.csv` (`station_id,name,address`) and `inputs/address_points.parquet` (GeoParquet, with parsed address fields).

Matching rules:
- A station matches an address point when the house number, street name, street type and the prefix and suffix directions all agree.
- Before comparing, drop anything in parentheses from the station address and ignore unit numbers.
- Treat these spellings as the same: `NORTH`/`N`, `SOUTH`/`S`, `EAST`/`E` and `WEST`/`W`. Likewise `STREET`/`ST`, `AVENUE`/`AVE`, `DRIVE`/`DR`, `ROAD`/`RD`, `BOULEVARD`/`BLVD`, `LANE`/`LN`, `CIRCLE`/`CIR`, `COURT`/`CT`, `PLACE`/`PL`, `PARKWAY`/`PKWY` and `HIGHWAY`/`HWY`. Change nothing else in street names.
- A direction must match exactly. A direction that is present on one side and missing on the other is not a match.
- Street types are the values used in the address points' `streettype` field (`WAY` is one, for example). When the last word of a station's street, after the spellings above are normalized, is one of those values, it is the street type. Otherwise the station's address has no street type.
- Where the station's address leaves out the street type, any street type is acceptable.
- If the same address exists in more than one place, use the ZIP code to choose. If it exists in only one place, it matches even when the ZIP differs from the station's.
- If several address points share the matching address (units in one building, for example), any one of them is acceptable.

Deliverable: `output/geocoded_stations.csv` with columns `station_id,matched,x,y`.
- One row per station.
- `matched` is `Y` or `N`.
- `x` and `y` are in NAD83 / UTM zone 12N (EPSG:26912) metres, left blank when `matched` is `N`.
