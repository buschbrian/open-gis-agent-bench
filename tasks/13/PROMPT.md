# Forest lost to development, 2001 to 2021

How many acres of land in Salt Lake County that was forest in 2001 were developed by 2021, according to NLCD?

Inputs: `inputs/nlcd_2001_land_cover.tif`, `inputs/nlcd_2021_land_cover.tif` and `inputs/county.gpkg`.

- Forest is NLCD classes 41, 42 and 43. Developed is classes 21 to 24.
- A pixel is in the county when its centre falls inside the county boundary.

Deliverable: `output/forest_to_developed.csv` with a single column, `acres`, and one row.
