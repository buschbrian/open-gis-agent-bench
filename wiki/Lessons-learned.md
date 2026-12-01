# Lessons learned building the dev set

Building the dev set took one day. An independent review afterwards found no error in the
ground truth, but it did turn up the problems below. Most are about the harness, not the
GIS.

## Data

- **Sentinel-2 metadata can be wrong for the files you have.** Earth Search's older
  `sentinel-2-l2a` COGs already have the +1000 offset removed, yet their STAC items still say
  to apply −0.1. In Collection 1 (`sentinel-2-c1-l2a`), the data and the metadata agree.
  Check the pixel values, not just the metadata.
- **Clip generously.** A DEM clip that cut off the watershed's edge made both engines agree on
  a truncated answer. Two-engine agreement doesn't catch a shared input problem. Look at a map
  of every answer.
- **Layers carry placeholder records.** The schools layer includes "Home School" and "Utah
  Fits All" rows, pre-K-only records, and virtual schools that aren't flagged online. A prompt
  that says "K-12 schools" without saying how to treat those has no single answer.

## Tasks and tolerances

- **Test the common shortcut, not just the two careful engines.** Both engines used fine
  buffers, so a tolerance tuned to their spread failed DuckDB's default 8-segment buffer.
- **Check the pitfall actually bites.** Some advertised traps (curvature on the viewshed,
  GDAL's slope on geographic coordinates) changed the answer less than the tolerance.

## Harness

- **Shared state lives in strange places.** WhiteboxTools stores its working directory in
  a `settings.json` inside the environment, and `--wd` rewrites it. One run's folder can leak
  to the next, and relative paths can fail.
- **Global instructions load more often than flags suggest.** Codex's `--ignore-user-config`
  still loaded the global AGENTS.md, and a fresh home was needed. Antigravity needed a
  separate profile folder.
- **Headless sandboxes need their own config.** On Windows, headless Codex rejected every shell
  command until its home config set `[windows] sandbox = "unelevated"`.
- **Pass a clean environment.** Inheriting the launching shell's variables gave agents tokens
  they had no need for.
- **Write the rule for changing a prompt before you need it.** When a model fails on an
  ambiguous prompt and the prompt is then fixed, every configuration that ran the old text
  must rerun, and both attempts must be reported.

## Independent review

A second model reviewing the whole build read only, with an explicit brief, found 3
blockers and 12 should-fix items. The builder had missed all of them. It's worth doing before
any results are trusted.
