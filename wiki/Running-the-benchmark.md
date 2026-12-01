# Running the benchmark

This is written for Windows, which the first runs used. The scripts are plain Python and
should work elsewhere with small changes to `scripts/run.py`.

## 1. Choose the folders

Set two environment variables. The archive must sit outside the home.

```powershell
$env:GISBENCH_HOME = 'D:\gisbench'            # data, frozen inputs, toolkit env, run folders, sign-in homes
$env:GISBENCH_ARCHIVE = 'D:\gisbench-archive' # logs, scratch, superseded attempts
```

Keep this repository (which holds the answers) outside both of them.

## 2. Install the toolkit

Copy `env/pixi.toml` and `env/pixi.lock` to `$env:GISBENCH_HOME\env`, then run `pixi install`
there. You get:
- GDAL 3.13;
- Python 3.12 with GeoPandas, Rasterio, DuckDB, pysheds (NumPy is pinned below 2.4), esda and
  libpysal;
- WhiteboxTools.

Then do three one-time steps:
- **Blank WhiteboxTools' `working_directory`** in
  `env\.pixi\envs\default\Library\bin\settings.json`, and make the file read-only. It is
  shared state between runs, and `--wd` rewrites it. `run.py` refuses to start if it isn't
  blank.
- **Install the DuckDB spatial extension once**, with `INSTALL spatial`, so that agents don't
  download it during a run.
- **Leave QGIS out.** The conda-forge QGIS 4.2.3 Windows build wouldn't start (a missing DLL
  entry point), which is why it isn't in the toolkit.

## 3. Fetch data and build inputs

```powershell
pixi run --manifest-path $env:GISBENCH_HOME\env\pixi.toml python data/fetch_sgid.py
```
```powershell
pixi run --manifest-path $env:GISBENCH_HOME\env\pixi.toml python data/fetch_rasters.py
```
```powershell
pixi run --manifest-path $env:GISBENCH_HOME\env\pixi.toml python scripts/prepare_inputs.py
```

Compare the result with `data/inputs_manifest.json`. Open SGID changes over time, so a later
snapshot can differ from the dev set's 2026-11-30 snapshot.

## 4. Sign each product in, in its own home

These homes keep user-level instructions, memory and skills out of the runs:
- **Codex:** run `codex login` with `CODEX_HOME=$env:GISBENCH_HOME\homes\codex`. Then copy
  `env/codex-home-config.example.toml` there as `config.toml` and edit the runs path.
- **Grok Build:** run `grok login` with `GROK_HOME=$env:GISBENCH_HOME\homes\grok`. Put a
  `config.toml` there that turns off every `[compat.claude]` and `[compat.cursor]` cell.
- **Antigravity:** the runner points `USERPROFILE` at `homes\agy`. Copy your DuckDB extension
  folder into `homes\agy\.duckdb`.
- **Claude Code:** the runner uses `--setting-sources "" --strict-mcp-config` and a deny-rules
  settings file.

## 5. Pilot, then run

```powershell
python scripts/run.py claude-sonnet-5-5 00
```
```powershell
python scripts/run_all.py
```

Task 00 is an unscored warm-up. `run_all.py` runs two configurations at a time, so wall times
stay comparable, and it skips tasks that already finished.

## 6. Scan and grade

```powershell
python scripts/scan.py
```

This writes `results/runs.csv`, `results/pilot_runs.csv` and `results/superseded_runs.csv`.
Look at every flagged run by hand before you trust a result.
