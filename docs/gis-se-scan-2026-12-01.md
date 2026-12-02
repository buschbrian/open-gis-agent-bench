# What GIS Stack Exchange is asking now (scan of 2026-12-01)

Source: the public Stack Exchange API (read only). Recent questions are from the last 14 days.
Top questions are the highest-voted from the past year, in 27 analysis-related tags. That
makes 202 unique questions. Question text is CC BY-SA 4.0, so any task built from one credits
it with a link. A prompt that closely adapts a question's wording is licensed CC BY-SA, not
CC BY.

## Volume

Questions asked from January 1 to December 1 of each year (API `total`):

| Year | Questions |
|---|---|
| 2018 | 13,458 |
| 2020 | 12,366 |
| 2022 | 9,752 |
| 2023 | 7,836 |
| 2024 | 4,629 |
| 2025 | 2,154 |
| 2026 | 785 |

That is down 94% from 2018. There were 22 questions in the last two weeks.

## What people ask

Rough topic tally of the 202. My tag-targeted pull over-represents analysis topics, so treat
it as indicative only.

| Topic | Questions |
|---|---|
| Software, how-to, other | 54 |
| Raster, terrain and hydrology | 54 |
| CRS and transformations | 42 |
| Remote sensing | 20 |
| Vector overlay and joins | 19 |
| Spatial statistics and interpolation | 7 |
| Networks and geocoding | 6 |

Many recent questions are about diagnosis: "why does my output look wrong?" Examples include
nonsensical slope, spectral indices out of range, a path that doesn't follow the surface, and
data in the wrong place after projection.

## Shortlist: questions that could become round 2 tasks on Utah public data

| SE question | What it asks (paraphrased) | Round 2 task idea | Family | Why it's hard |
|---|---|---|---|---|
| [501773](https://gis.stackexchange.com/q/501773) | Area of each burn-severity class from a dNBR map | Acres by USGS burn-severity class for a recent Utah fire, from pre- and post-fire Sentinel-2 | Remote sensing | Offset and scale; SWIR at 20 m against NIR at 10 m; cloud masking; class thresholds; area units |
| [501477](https://gis.stackexchange.com/q/501477) | Spectral index values outside the normal range | The same, from Landsat Collection 2 Level-2 | Remote sensing | Landsat's scale and offset (×0.0000275 − 0.2), a different trap from Sentinel-2's |
| [499513](https://gis.stackexchange.com/q/499513) | Median of a 90-band raster | Median summer NDVI composite from 8 to 10 Sentinel-2 scenes, per park | Remote sensing | Long, multi-scene, per-scene masking; median against mean |
| [501386](https://gis.stackexchange.com/q/501386) | Count of valid pixels across a mosaic | Clear-sky observation count per pixel across a summer stack; share of the county with at least 5 | Remote sensing | Stacking, masks, NoData |
| [501114](https://gis.stackexchange.com/q/501114) | Percent of area per 100 m elevation band | Hypsometry of the Big Cottonwood watershed. The agent must delineate the watershed first. | Terrain | Chains two workflows; band edges; units |
| [499458](https://gis.stackexchange.com/q/499458) | Longest flow path to the source | Longest flow path above the Big Cottonwood gauge: its length and its source cell | Hydrology | Flow direction, accumulation and path tracing; easy to get wrong |
| [501500](https://gis.stackexchange.com/q/501500) | Slope from a filled DEM looks nonsensical | Diagnose and fix: given a broken slope workflow and its output, produce the correct steep-ground share | Terrain, diagnosis | The agent must find the cause, not just run a recipe |
| [500445](https://gis.stackexchange.com/q/500445) | A path that doesn't follow the surface | Surface (3D) length and elevation gain of the Grandeur Peak trail from the DEM | Terrain | Densifying the line, sampling, units |
| [501750](https://gis.stackexchange.com/q/501750), [500590](https://gis.stackexchange.com/q/500590) | One feature per unique overlap of many polygons; overlap levels | Area covered by 1, 2, 3 or more park walksheds, or unique combinations of fire-response areas | Overlay | Union with overlap bookkeeping |
| [498412](https://gis.stackexchange.com/q/498412) | Total intersection area across several polygon layers | Multi-hazard acres per tract: landslide, liquefaction and fault-zone, with overlaps counted once | Overlay | Several layers, a dissolve, double counting |
| [500113](https://gis.stackexchange.com/q/500113) | Intersection points of lines that share no vertices | Street intersections in Millcreek from road centerlines, excluding grade-separated crossings | Vector | Overpasses and line noding; needs a stated rule |
| [500892](https://gis.stackexchange.com/q/500892) | Join polygon attributes to points only when an attribute matches | Address points to parcels only where the addresses agree; report the mismatches | Joining | A conditional join; dirty strings |
| [500160](https://gis.stackexchange.com/q/500160) | Data exported with a projection or scale factor lands in the wrong place | Survey points in ground coordinates (US survey feet, with a combined scale factor): return them on the grid in UTM | CRS | The most common topic on the site; easy to get subtly wrong |
| [498359](https://gis.stackexchange.com/q/498359) | Estimate values at points from another point layer | IDW estimates at schools from monitoring stations, with stated power and neighbours | Statistics | The method choice must follow the prompt |

Not usable as tasks: software errors, installs, layouts and cartography, Survey123, SDK
questions, and KML rendering.

## Ideas this scan adds to round 2

- **Diagnosis tasks.** Hand the agent a broken workflow, its wrong output and the inputs, and
  grade the corrected output. Recent questions lean this way, and it tests understanding, not
  recipe following.
- **Chained tasks.** One task's output feeds the next (watershed, then hypsometry, then longest
  flow path). Longer runs, more planning, more places to skip a step.
- **CRS tasks earn more weight.** They're the most common real topic, and the paper found CRS
  misalignment in 244 of its 349 tasks.
