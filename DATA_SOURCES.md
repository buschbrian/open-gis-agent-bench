# Data sources

Nothing raw is committed. `data/fetch_sgid.py` and `data/fetch_rasters.py` download the inputs,
`scripts/prepare_inputs.py` builds each task's frozen input folder, and
`data/inputs_manifest.json` records SHA-256 hashes, so you can confirm you rebuilt the same
files. The ground-truth files in `groundtruth/` are derived from these sources.

| Source | Used in | Where it comes from | Terms |
|---|---|---|---|
| UGRC Open SGID: county and municipal boundaries, address points, fire stations, schools, 2020 tracts, land ownership, Salt Lake County parcels (LIR), Quaternary faults, local parks, NHD gauges and streams | 00 to 06, 08, 10 to 13 | Open SGID, UGRC's public read-only PostGIS database. The login is published at [github.com/agrc/open-sgid](https://github.com/agrc/open-sgid). Snapshot taken 2026-11-30. | Utah Geospatial Resource Center data; see [gis.utah.gov](https://gis.utah.gov) for each layer's terms. Credit UGRC and the data stewards. |
| USGS 3DEP 1/3 arc-second DEM, tile n41w112 | 07 to 09 | The National Map staged products on AWS (`prd-tnm.s3.amazonaws.com`) | US Government work, public domain. Credit the U.S. Geological Survey. |
| Sentinel-2 L2A, Collection 1, `S2C_T12TVL_20260730T181809_L2A` (B04, B08, SCL, STAC item) | 12 | Element 84 Earth Search on AWS | Copernicus Sentinel data are free and open; credit as "Contains modified Copernicus Sentinel data (2026)". |
| NLCD 2001 and 2021 land cover (CONUS) | 13 | MRLC GeoServer WCS (`www.mrlc.gov/geoserver/mrlc_download/wcs`) | US Government work, public domain. Credit MRLC and USGS. |

## Two traps found while building

- **Sentinel-2 offset metadata.** Earth Search's older `sentinel-2-l2a` COGs already have the
  +1000 offset removed, yet their STAC items still list an offset of −0.1. In the Collection 1
  (`sentinel-2-c1-l2a`) COGs, the data and the metadata agree. Task 12 uses Collection 1.
- **Extent.** Clip a DEM generously around a watershed. The first clip here cut off the Big
  Cottonwood watershed's east edge, and both engines then agreed on the wrong, truncated
  answer.
