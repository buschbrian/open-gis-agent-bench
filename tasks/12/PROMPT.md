# Summer NDVI for Millcreek parks

What is the mean NDVI of each Millcreek park in the July 30, 2026 Sentinel-2 scene?

Inputs:
- `inputs/S2C_12TVL_20260730_B04.tif`, `inputs/S2C_12TVL_20260730_B08.tif` and `inputs/S2C_12TVL_20260730_SCL.tif`: Sentinel-2 L2A bands and the scene classification layer, clipped and otherwise as distributed.
- `inputs/S2C_T12TVL_20260730T181809_L2A.json`: the scene's STAC item.
- `inputs/millcreek_parks.gpkg`.

Rules:
- Compute NDVI from surface reflectance.
- Use the scene classification layer to mask out clouds, shadows, water, snow and bad pixels. Keep only SCL classes 4, 5 and 7.
- A pixel belongs to a park when its centre falls inside the park polygon.
- Average NDVI over a park's valid pixels. Leave out parks with fewer than 10 valid pixels.

Deliverable: `output/park_ndvi.csv` with columns `park_id,mean_ndvi`.
