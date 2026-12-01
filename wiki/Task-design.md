# Task design

A task is a question, a set of frozen public inputs, an output contract, and an answer
computed twice.

## The parts

1. **Prompt** (`tasks/NN/PROMPT.md`). It is written the way a practitioner would ask, and it
   ends with the deliverable spelled out: file name, columns, and the CRS or units where they
   matter. `tasks/ENVIRONMENT.md` is appended to every prompt. It describes the folder
   layout and the toolkit, and asks the agent to work offline.
2. **Inputs.**
   - `data/` snapshots public sources once, and `scripts/prepare_inputs.py` builds each
     task's folder.
   - Inputs are deliberately left as they come: a GeoJSON in degrees, a DEM in NAD83
     geographic coordinates, Sentinel-2 bands with their offset still applied, a mailing-city
     field that doesn't match the boundaries.
3. **Contract** (`tasks/contracts.json`). It gives the key column, each value's tolerance,
   and the CRS and IoU threshold for polygons.
4. **Ground truth from two engines.**
   - Engine A uses GeoPandas, Rasterio, GDAL, pysheds and esda. Engine B uses DuckDB
     spatial, WhiteboxTools, rasterstats and hand-written NumPy.
   - B must pass strict against A. A disagreement means the task, not the engine, needs
     work first.

## What makes a task fair

- **One defensible answer.** Every rule that decides the answer is in the prompt. Example:
  task 03 first asked for "K-12 schools" on a layer that also holds pre-K, placeholder and
  unflagged virtual records. A model read it the way a practitioner might and failed. Now the
  prompt says exactly which records count.
- **Tolerances that pass valid shortcuts and fail the pitfall.** Example: task 06 at ±0.5
  points failed DuckDB's and PostGIS's default 8-segment buffer on one tract of 251. At ±0.75
  points that buffer passes, while the 800 m shortcut, QGIS's 5-segment default and
  undissolved buffers still fail.
- **A reference that isn't at one edge of the valid methods.** Example: task 07's reference
  (reproject to UTM, bilinear, Horn) gave the lowest steep share of the valid methods tried,
  so the tolerance was widened to ±2.0 points to cover them.
- **A pitfall that bites.** Check that the trap actually changes the answer by more than
  the tolerance. With GDAL 3.13, `gdaldem slope` on geographic coordinates already gets
  close to the reference, so the "forgot the z-factor" trap bites only on hand-written slope
  code.

## Families

The tasks follow the paper's five families: spatial joining and geocoding, overlay and
suitability, terrain and hydrology, spatial pattern analysis, and remote sensing. A sixth,
"outside everyday GIS", is open for tasks that people who don't do GIS daily would still ask,
for example "which of these addresses are inside the flood zone?"
