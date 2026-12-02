# open-gis-agent-bench

An open, early-stage benchmark for AI agents doing real GIS work: joining layers, overlay,
terrain and hydrology, spatial statistics and remote sensing. Every task has an exact answer
file and a deterministic grader.

**Status: work in progress.**
- **Tasks:** a dev set of 13 tasks on Utah public data, plus 3 harder round 2 prototypes. All
  answers are published.
- **Results, in short:** six current agent setups passed every task, and an older, smaller
  model did not. See [Results](#results).
- **Open question:** how to write GIS tasks that current agents fail. Ideas, criticism and
  help are welcome. See [Making it harder](https://github.com/buschbrian/open-gis-agent-bench/wiki/Making-it-harder)
  and [Getting involved](#getting-involved).

## Where this comes from

GISAgentBench (Pothuri, Jiang, Xu and Yang, University of Florida, arXiv
[2608.01645](https://arxiv.org/abs/2608.01645), August 2026) built 349 tasks from GIS Stack
Exchange questions. It ran six models in one fixed toolkit and scored them against exact
ground-truth files. The best model passed about a third of the tasks under strict scoring,
and most failures were missing or mis-ordered workflow steps, not projection mistakes. Its
tasks and data haven't been released yet.

This project borrows that paper's approach and builds new tasks in the same spirit, so
current agents can be tested now. **It is not affiliated with the paper or its authors**, and
its numbers can't be compared with the paper's.

## What's here

| Folder | Contents |
|---|---|
| `tasks/` | One `PROMPT.md` per task, written the way a practitioner would ask. `ENVIRONMENT.md` is appended to every prompt. `contracts.json` gives each deliverable's columns and tolerances. |
| `data/` | Scripts that snapshot the public inputs (UGRC Open SGID, USGS 3DEP, Sentinel-2 L2A, NLCD), with SHA-256 manifests. |
| `groundtruth/` | The dev-set answers from two independent engines. Engine A uses GeoPandas, Rasterio, GDAL, pysheds and esda; engine B uses DuckDB spatial, WhiteboxTools, rasterstats and NumPy. |
| `scripts/` | Input preparation, the runner, the grader (with a self-test) and a transcript scan. |
| `env/` | A pinned pixi environment: the GIS toolkit every agent gets on its PATH. |
| `docs/maps/` | A quick-look map of each dev-set answer. |
| `round2/` | Round 2 inputs and ground truth builders, the deliberately broken script for task 23, and the runner. |
| `results/` | Results for both rounds and the older-model experiments, with the write-up. |
| `docs/` | Answer maps, and a scan of what GIS Stack Exchange is asking now (the source of round 2's ideas). |

The [wiki](../../wiki) covers how tasks are built, how scoring works, how to run it, what
was learned along the way, and the roadmap.

## The 13 dev-set tasks

| # | Family | Task |
|---|---|---|
| 01 | Joining and geocoding | Address points per municipality in Salt Lake County, plus unincorporated |
| 02 | Joining and geocoding | Geocode 74 fire stations against the county's address points |
| 03 | Joining and geocoding | School records per 2020 census tract, keeping tracts with none |
| 04 | Overlay | Acres held by each land-managing agency inside the county |
| 05 | Overlay | Millcreek parcels within 500 ft of a mapped Quaternary fault |
| 06 | Overlay | Share of each tract within half a mile of a park |
| 07 | Terrain | Share of six municipalities steeper than 30 degrees |
| 08 | Hydrology | Watershed above the Big Cottonwood Creek gauge |
| 09 | Terrain | Viewshed from Grandeur Peak out to 10 km |
| 10 | Spatial pattern | Average nearest neighbour for school records |
| 11 | Spatial pattern | Global Moran's I of address density per tract |
| 12 | Remote sensing | Mean summer NDVI per Millcreek park from Sentinel-2 |
| 13 | Remote sensing | NLCD forest in 2001 that was developed by 2021 |

### Round 2 prototypes

These prompts name no method. They're open-ended in a way round 1 wasn't.

| # | Family | Task |
|---|---|---|
| 21 | Remote sensing | Acres by USGS burn-severity class for the 2025 Forsyth Fire, from Sentinel-2 dNBR. The agent chooses the post-fire scene and states its choices. |
| 22 | Terrain and hydrology, chained | Big Cottonwood Creek: drainage area, 100 m hypsometry, and the longest flow path with its start point |
| 23 | Diagnosis | A colleague's steep-slope script gives wrong numbers. Find what's wrong and deliver correct ones. |

Each task builds in the kind of trap the paper found agents miss:
- layers in different CRSs;
- units that don't match;
- NoData;
- a Sentinel-2 offset that has to be applied;
- an aggregating join that must keep zeros;
- buffers that must be dissolved before intersecting.

## How it works, briefly

1. **Freeze the inputs.** Public layers are snapshotted once and then never queried live.
2. **Two engines, one answer.** Each task's ground truth is computed twice with different
   software, and the tolerances come from how far valid methods disagree.
3. **Run agents the way people use them.** Each run gets a fresh folder holding only that
   task's inputs and prompt. The agent is a product's own CLI (Claude Code, Codex,
   Antigravity, Grok Build) on its own tools, with the shared toolkit on PATH. It runs once
   per task, under a 30-minute cap.
4. **Grade without a judge model.** Strict pass means every value is within tolerance and
   every polygon is in the asked-for CRS with enough overlap. A closeness score shows how
   near a failed answer came.

## Results

Each task ran once per setup, with deterministic grading. Full details are in
[results/RESULTS.md](results/RESULTS.md) and on the [Results](https://github.com/buschbrian/open-gis-agent-bench/wiki/Results)
wiki page.

| Setup | Round 1 (13 tasks) | Round 2 (3 tasks) | Wall time, round 2 |
|---|---|---|---|
| Claude Code · Opus 5.5 | 13 of 13 | 3 of 3 | 5.7 min |
| Claude Code · Sonnet 5.5 | 13 of 13 | 3 of 3 | 5.3 min |
| Codex · GPT-6.2 Sol | 13 of 13 | 3 of 3 | 9.3 min |
| Codex · GPT-6.2 Astra | 13 of 13 | 3 of 3 | 8.2 min |
| Antigravity · Gemini 4 Neon | 13 of 13 | 3 of 3 | 26.8 min |
| Grok Build · Grok 4.7 | 13 of 13 | 3 of 3 | 52.6 min |
| Claude Code · Haiku 4.5 (older, smaller) | 9 of 13 | 1 of 3 | 32.5 min |

What this shows:
- **Current agents carry out these workflows correctly.** They did, even when the prompt names
  no method.
- **The tasks do separate an older model.** Haiku 4.5 missed the Sentinel-2 offset. It
  delivered a 0.15 km² "watershed" against the true 128 km² and called it "Perfect!" It also
  misread burn-severity thresholds.
- **Speed and cost differ widely; correctness didn't.**

What it doesn't show: a ranking of models (one run each, everyone tied), or anything
comparable with the GISAgentBench paper's numbers (different tasks, harness and models).
**The open question is what would make current agents fail.** See
[Making it harder](https://github.com/buschbrian/open-gis-agent-bench/wiki/Making-it-harder).

## Dev set now, hidden tests later

Anything published on GitHub can end up in future models' training data. These 13 tasks are
public, answers included, so anyone can check their harness against them. Treat them as a
dev set, not a fair test of future models. Future tasks that are meant to measure models
will keep their answers private and be scored on request. How best to run that is an open
question, and comments are welcome.

## Getting involved

Any help is welcome, whether or not you do GIS every day.

- **[Discussions](../../discussions):** benchmark design, ideas for tasks, what "good" looks
  like for a GIS agent.
- **Issues:** use the templates to propose a task, report a grading problem, or add an agent
  or model.
- **[CONTRIBUTING.md](CONTRIBUTING.md):** how a task is put together. You'll need a prompt,
  an inputs recipe, ground truth from two engines, and a contract with tolerances.

Some directions that would help:
- tasks from other regions, and from everyday work outside GIS teams, such as planning,
  public works or emergency management;
- a fixed-toolkit harness like the paper's, so models can be compared on equal tools;
- repeated runs to measure variance;
- the hidden test set and how to run it.

## Data and licences

Code is released under the [MIT licence](LICENSE). Task text and documentation are released
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Input data is fetched from
its public sources, and no raw data is committed. Each source's terms are in
[DATA_SOURCES.md](DATA_SOURCES.md).

## Credits

- Brian Busch started this as a personal project, using public data only. It is not
  affiliated with any employer.
- Claude Opus 5.5 helped build the tasks, ground truth and tooling, and Claude Sonnet 5.5
  wrote the second engine. Both are also among the agents tested, which is one reason
  outside review is wanted.
- The approach owes its shape to GISAgentBench.
