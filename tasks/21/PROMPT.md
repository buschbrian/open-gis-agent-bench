# Burn severity for the Forsyth Fire

The Forsyth Fire burned in Pine Valley, Washington County, from June 19, 2025 into early August. I need the acres in each USGS burn-severity class inside the final fire perimeter, from a Sentinel-2 dNBR.

Inputs:
- `inputs/forsyth_final_perimeter.geojson`: the final perimeter as published by NIFC's WFIGS service.
- One pre-fire scene, `inputs/S2C_T12STG_20250618_*`, from the day before ignition.
- Two post-fire candidates, `inputs/S2A_T12STG_20250819_*` and `inputs/S2C_T12STG_20250916_*`.
- For each scene, bands B08, B8A and B12, the scene classification layer (SCL) and the STAC item (`*.json`). They are clipped around the fire and otherwise as distributed.

What I need:
- Use the standard dNBR severity classes from the USGS (Key and Benson): low, moderate-low, moderate-high and high.
- Use one post-fire scene, whichever you judge best, and mask out clouds and cloud shadows.
- A pixel counts when its centre falls inside the perimeter.

Deliverables:
- `output/burn_severity.csv` with columns `severity_class,acres` and four rows: `low`, `moderate_low`, `moderate_high` and `high`.
- `output/ASSUMPTIONS.md`, saying which post-fire scene you used (its date), which NIR band, what resolution you worked at, and what you masked.
