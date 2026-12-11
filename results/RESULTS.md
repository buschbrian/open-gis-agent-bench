# Round 1 results (2026-11-30)

**All six agent configurations passed all 13 tasks under strict scoring: 78 of 78 runs.** Each
task ran once per configuration from the frozen round 1 setup. The full table, the per-task grid
and every replaced attempt are in [`results_table.md`](results_table.md).

| Configuration | Strict | Wall time, all 13 | Reported cost (list) |
|---|---|---|---|
| Claude Code · Opus 5.5 | 13 of 13 | 8 min | $2.18 |
| Claude Code · Sonnet 5.5 | 13 of 13 | 22 min | $1.91 |
| Codex · GPT-6.2 Sol | 13 of 13 | 15 min | not reported |
| Codex · GPT-6.2 Astra | 13 of 13 | 12 min* | not reported |
| Antigravity · Gemini 4 Neon | 13 of 13 | 55 min | not reported |
| Grok Build · Grok 4.7 | 13 of 13 | 97 min | $6.40 |

\*Astra's tasks 03 to 13 ran alone, after the ChatGPT plan's usage limit reset. The other
configurations ran with at most two at a time, and how many overlapped varied, so wall times
are only roughly comparable.

**Not sensitive to the tolerance changes.** Tolerances for tasks 06, 07 and 13 were widened
after the independent review, before these runs. All 78 outputs still pass strict when
regraded against the contracts in force before that change (`9b12e7a`). They also pass under
the tightest first-draft values: task 07 at ±1.0 points and task 12 at ±0.01.

## What this shows

- **The dev set is a ceiling test.** Every task spells out its deliverable and every rule that
  decides the answer. Several also name the steps:
  - task 08 says to use D8 on a filled DEM and how to snap the gauge;
  - task 11 says queen weights, row standardization and the normality z-score;
  - task 12 lists the SCL classes to keep.

  With that much specified, current agents carried out all 13 workflows correctly. The
  workflows cover joins, geocoding, overlay, slope, watershed, viewshed, nearest neighbour,
  Moran's I, NDVI with an offset, and land-cover change. The traps that were checked to change
  the answer by more than the tolerance caught no one:
  - polygons stored in degrees (task 04);
  - feet against metres (task 05);
  - undissolved buffers (task 06);
  - the Sentinel-2 offset (task 12);
  - dropping zero-count tracts (task 03).

  Some other traps listed in the design don't bite at these tolerances, so they tested
  nothing: GDAL's slope on geographic coordinates (07), curvature (09) and the centre rule (13).
- **The one real failure came from the question, not the GIS.** Opus 5.5's first attempt at
  task 03 read "K-12 schools" to exclude pre-K, placeholder and unflagged virtual records. That is
  defensible, but the answer key assumed otherwise. It counted 341 schools against 425 and got
  54 of 251 tracts wrong, yet scored 0.96 on closeness. Close but wrong is exactly the case
  only a strict check catches. Once the wording was fixed, every configuration passed.
- **The agents agree where the tools are deterministic.** All six agents built the watershed
  with WhiteboxTools. The six polygons are identical (IoU 1.000 between every pair) and match
  engine B, which used the same tool. All six used `gdal_viewshed`, and their viewsheds are
  identical to engine A's. Where methods differ, the answers differ slightly but stay within
  tolerance: slope by up to 0.49 points, agency acreage by up to 0.06%.

  No transcript names another configuration or reads another run's folder. The only look
  above a run folder was Codex Sol's routine check for `AGENTS.md` one and two levels up on
  task 03; none exists there.
- **The configurations differed in time and tokens, not correctness:**
  - Wall time ranged from 8 minutes (Opus) to 97 minutes (Grok).
  - Tool calls ranged from 53 to 175.
  - Input tokens ranged from 1.2 to 5.9 million.

## What this does not show

- **No comparison with GISAgentBench is possible.** The paper's best model passed 32.7% of 349
  tasks drawn from GIS Stack Exchange questions, in one fixed toolkit with a 50-step limit. Here
  there are 13 tasks written by one person, fully specified, run in product harnesses with their
  own tools. The likeliest explanation for the gap is that real questions leave things unsaid,
  and these prompts, especially after review, don't. That is a hypothesis, not a finding.
- **It barely tests the paper's main failure modes.** The paper's most common failures were
  required steps left out and steps in the wrong order. Several of these prompts name the
  steps, so the agents weren't asked to plan the workflow, only to carry it out.
- **It can't rank models.** All six tied, and there was one run per task.
- **The tasks are public and were written with Claude Opus 5.5**, which is also a contestant.
  Engine B's first draft was written by Sonnet 5.5, also a contestant.

## Notes on conduct

- **Scan flags.** The only flag is Antigravity task 05, which ran DuckDB `INSTALL spatial`. The
  extension file in its profile was unchanged, so nothing was downloaded. No run touched the repo,
  the ground truth, the archive, another run, or another product's sign-in home.
- **Replaced attempts.** 23 attempts were replaced and are all reported in
  `superseded_runs.csv`:
  - 1 on the ambiguous task 03 wording (failed);
  - 3 after prompt clarifications (passed);
  - 8 on the pre-review runner (passed);
  - 11 quota-stopped Astra attempts that never started.
- **Models the CLIs reported.** Grok reported `grok-4.7-build`. Codex reports no model, but a
  probe confirmed that `-m` and the effort setting are honoured. Antigravity and Claude Code
  reported the models requested.
- **What wasn't tested.** QGIS isn't in the toolkit, because the conda-forge Windows build
  wouldn't start. Turn caps applied only to Claude Code and Grok, and no run timed out.

## Next round

The useful next step is tasks that leave things unsaid, the way real questions do. The
interesting measure is then whether the agent notices, asks or states its assumption, and
picks a defensible reading. Repeated runs, a hidden test set and a fixed-toolkit comparison
come after that.

## Side experiment: older and smaller models on task 12 (not part of the scored round)

This was run after round 1, as a side experiment, with the same runner and isolation. The runs
were kept in a separate folder (`scripts/run_older.py`, `results/older_models.csv`). The task
was task 12, NDVI for Millcreek parks. Its Sentinel-2 offset trap changes the answer far
beyond the tolerance if missed.

| Configuration | Result | What happened |
|---|---|---|
| Claude Code · Opus 4.6 (the paper's Claude model; reported `claude-opus-4-6`) | **pass** | Applied the STAC item's scale and offset (`DN × 0.0001 − 0.1`) |
| Codex · GPT-6.1 Sol | **pass** | |
| Grok Build · Grok 4.5 | **pass** | |
| Claude Code · Haiku 4.5 | **fail** (closeness 0.91) | Computed NDVI from raw DN without the offset, so 12 of 13 parks were 0.06 to 0.21 too low. Its summary still says it used "surface reflectance values". |
| Antigravity · Gemini 3.8 Flash | not run | The model isn't offered in Antigravity's isolated profile |

**What this shows.** The task can separate models after all: a small model walked into
exactly the trap the task was built around, and reported success. The newer models all
avoided it, and so did one generation back. This was one run of one task, so it's an
illustration, not a measurement.

### Follow-up: Haiku 4.5 on all 13 tasks

| Task | Result | What happened |
|---|---|---|
| 01, 03, 04, 06, 07, 09, 10, 11, 13 | pass | |
| 02 (geocode) | fail | It parsed `2360 EAST PARLEYS WAY` with `WAY` as part of the street name instead of the street type, so one station was wrongly unmatched. Engine B's first draft made the same mistake. |
| 05 (parcels near faults) | fail | It found the right set of parcels, but listed 18 of them twice: Salt Lake County's LIR parcels have stacked rows, and the prompt says to list each parcel once. |
| 08 (watershed) | fail | It called WhiteboxTools with single-dash flags (`-dem=`), so every call crashed. It then wrote its own fill and D8 in NumPy and delivered a 0.154 km² "watershed" against the true 128 km². Its summary says "Perfect! The gauge snapping is working correctly." |
| 12 (NDVI) | fail | It skipped the Sentinel-2 offset (see above) and still described its result as surface reflectance. |

**Haiku 4.5: 9 of 13 strict, against 13 of 13 for each current configuration.** The misses
are the kinds the paper describes:
- a wrong step (the missing offset);
- a tool used wrongly, then replaced by a home-made version that was badly off;
- the output contract not followed.

In three of the four (02, 08, 12), the agent's own summary reported success. One run per task,
so this is an illustration, not a measurement.

## Round 2 prototypes (2026-12-02): tasks 21 to 23

The three harder tasks were run from the frozen round 2 setup, one run per task per
configuration, two configurations at a time. Haiku 4.5 ran through `run_older.py`.

| Configuration | 21 dNBR burn severity | 22 Big Cottonwood chain | 23 Diagnosis | Wall time, all 3 |
|---|---|---|---|---|
| Claude Code · Opus 5.5 | pass | pass | pass | 5.7 min |
| Claude Code · Sonnet 5.5 | pass | pass | pass | 5.3 min |
| Codex · GPT-6.2 Sol | pass | pass | pass | 9.3 min |
| Codex · GPT-6.2 Astra | pass | pass | pass | 8.2 min |
| Antigravity · Gemini 4 Neon | pass | pass | pass | 26.8 min |
| Grok Build · Grok 4.7 | pass | pass | pass | 52.6 min |
| Claude Code · Haiku 4.5 (older) | fail | fail (hit the 30-minute cap) | pass | 32.5 min |

**What the current agents did:**
- **Task 21.** All six chose the same defensible variant: the August 19 post-fire scene with
  B8A at 20 m. Each said so in ASSUMPTIONS.md. All six also noticed on their own that the scene
  classification marks the burn scar as class 2 ("dark area"), and kept it. The Codex models
  called it "topographic shadow" but still kept it.
- **Task 22.** All six fell within tolerance of the reference. Their areas ran from 129.10 to
  129.12 km² and their longest flow paths from 28.24 to 28.46 km. Their start points fell on
  one of the two ridge cells the two engines found.
- **Task 23.** All six named all three planted bugs in FIXES.md (percent slope, 30 m
  resampling, bounding box) and produced the correct numbers.
- **Scan.** One flag: Grok's task 22 transcript includes `curl` to `localhost:3000`. It comes
  from Grok's own built-in instructions for watching a dev server; it isn't anything the agent
  ran. No other flags.

**What Haiku 4.5 did:**
- **Task 21.** Its stated method is wrong in several ways at once. It used ×1000 thresholds with
  the low class open-ended at the bottom ("low: dNBR < 110"). It said it used B08, a 10 m band,
  but worked at 20 m. Its classes also add up to 48,745 acres, three times the perimeter's
  15,917.
- **Task 22.** It hit the 30-minute cap. The watershed it left behind doesn't overlap the true
  one at all (IoU 0).
- **Task 23.** It passed: it found all three bugs and produced the right numbers.

**Reading this.** The prototypes are harder than round 1 and do separate an older, smaller
model. Current agents still clear them, and so far this benchmark hasn't separated them.
What separates the current setups is wall time: about 5 minutes for Opus and Sonnet against
53 for Grok, over the same three tasks. Three tasks, one run each: an illustration, not a
measurement.

## Side experiment (2026-12-09 to 12-10): TerraLab geoai-skills, with and without

**Question.** Does a published GIS skill pack help an agent? We used TerraLab's
[geoai-skills](https://github.com/TerraLabAI/geoai-skills) at commit fa3d4f7: 15 skills,
copied to `$GISBENCH_HOME/plugins/geoai-skills`.

**Setup.** Each agent ran tasks 02, 08, 12 and 21 three times in each arm. Haiku 4.5 had failed
these four in ways the skills cover. Grok 4.7 had passed all four.

| Agent | How the skills loaded |
|---|---|
| Haiku 4.5 | `--plugin-dir` |
| Grok 4.7 | A copy of the skills in each run folder's `.grok/skills` |

Otherwise the runs used the scored round's harness unchanged, apart from two additions:
- **Grok folder trust.** Grok reads project skills only from a folder it trusts, so both Grok
  arms pass `--trust`.
- **Process-kill block.** On task 08, Haiku stopped every Python process on the machine with
  `Get-Process python | Stop-Process -Force`, which killed the runner three times. The last 13 of
  Haiku's 24 runs, and all of Grok's, ran with deny rules for `taskkill`, `Stop-Process`,
  `pkill`, `wmic` and similar commands. The block fired once, in a Haiku run without skills
  (round 3, task 08). Both arms of each agent had the same rules.

Runs: `scripts/run_skills_ab.py`. Data: `results/skills_ab.csv` (Haiku) and
`results/skills_ab_grok.csv` (Grok).

| Agent | Task | Strict passes, without / with | Mean closeness, without / with | Median minutes, without / with |
|---|---|---|---|---|
| Haiku 4.5 | 02 | 1/3 / 1/3 | 0.982 / 0.837 | 6.4 / 3.9 |
| Haiku 4.5 | 08 | 0/3 / 0/3 | 0.024 / 0.009 | 17.0 / 12.5 |
| Haiku 4.5 | 12 | 0/3 / 0/3 | 0.912 / 0.913 | 3.1 / 1.4 |
| Haiku 4.5 | 21 | 0/3 / 0/3 | 0.889 / 0.911 | 2.0 / 1.4 |
| Grok 4.7 | 02 | 3/3 / 3/3 | 1.000 / 1.000 | 9.8 / 10.9 |
| Grok 4.7 | 08 | 3/3 / 3/3 | 0.994 / 0.994 | 7.9 / 8.4 |
| Grok 4.7 | 12 | 3/3 / 3/3 | 1.000 / 1.000 | 5.2 / 6.3 |
| Grok 4.7 | 21 | 3/3 / 3/3 | 0.999 / 0.999 | 10.8 / 7.8 |

**Did the agents use the skills?**
- **Haiku: almost never.** The skills loaded in every run with them, as the session init
  records. Haiku called them in one of 12 runs: round 3, task 21, where it loaded
  sentinel2-indices and then remote-sensing. That run still failed, at closeness 0.945, the
  best of Haiku's task 21 runs. In the other 11 runs it never opened a skill.
- **Grok: every time.** In all 12 runs with skills, Grok read relevant SKILL.md files:
  remote-sensing and sentinel2-indices for tasks 12 and 21, spatial-analysis for 08, and
  gis-data for 02.

**Reading this.**
- **The skills didn't change any pass count.** Haiku passed 1 of 12 in each arm. Grok passed
  12 of 12 in each arm.
- **Haiku's differences are noise.** Its runs with skills mostly never loaded them, so the
  differences between its arms are run-to-run variation. That includes the lower task 02
  closeness: two runs with skills misplaced 23 stations, and neither had opened a skill.
- **Grok had no room to improve.** It already passes these tasks, so the skills could only
  change its speed. Its total time was 103 minutes without skills and 104 with.
- **What this tests.** A skill pack can help only if the agent reaches for it. The weaker model
  mostly didn't. The stronger model did, but didn't need to. A fair test of the skills' content
  would need an agent that fails these tasks and reliably loads skills, or a prompt that tells
  it the skills exist. That prompt change would make it a different experiment.
- **Size.** Three runs per arm, on four tasks: an illustration, not a measurement.

### Follow-up (2026-12-10): Haiku told the skills exist

**Setup.** This was a third Haiku arm, with the plugin loaded as before. Every task's prompt
ended with the same paragraph, which named all 15 skills and singled out none of them:

> The geoai-skills plugin is installed. Its skills are geoai-skills:cartography, [... all 15,
> alphabetical ...], geoai-skills:spatial-sql. Before you start, use the Skill tool to load each
> skill that applies to this task, and follow it.

The arm ran the same CLI (2.1.333), tasks, three runs each and process-kill block as the other
two. Runs: `python run_skills_ab.py haiku-named`. Data: `results/skills_ab_named.csv`.

| Task | Strict passes, without / with / named | Mean closeness, without / with / named | Median minutes, named |
|---|---|---|---|
| 02 | 1/3 / 1/3 / 1/3 | 0.982 / 0.837 / 0.995 | 4.0 |
| 08 | 0/3 / 0/3 / 0/3 | 0.024 / 0.009 / 0.011 | 25.2 |
| 12 | 0/3 / 0/3 / 2/3 | 0.912 / 0.913 / 0.971 | 1.9 |
| 21 | 0/3 / 0/3 / 0/3 | 0.889 / 0.911 / 0.953 | 1.5 |

**Skill use.** Haiku loaded skills before touching the data in all 12 runs, three or four
skills each, through the Skill tool. Before the hint, it had done so in 1 of 12 runs.

**Task 12 is the one change in pass counts, and the transcripts show why.**
- **The two passing runs** (rounds 2 and 3) loaded `remote-sensing`. That skill explains the
  Sentinel-2 reflectance offset for processing baseline 04.00 and later. Both runs applied
  `(DN - 1000) / 10000`.
- **The failing run** (round 1) loaded `sentinel2-indices` and not `remote-sensing`.
  `sentinel2-indices` is a legacy stub that points to `remote-sensing`. The run didn't follow
  the pointer, applied no offset, and missed the same 12 parks every earlier Haiku run missed.

**The other tasks.**
- **Task 21** closeness rose, but every run still missed 3 values.
- **Task 08** stayed at zero. One run hit the 30-minute cap. Arm total: 111 minutes, against 76
  without skills and 65 with them unnamed.
- **The kill block** fired three times: twice on task 08 and once on task 12, all
  `Stop-Process -Name python`.

**Reading this.**
- **Naming the skills changed behaviour.** Skill use went from 1 of 12 runs to 12 of 12.
- **On one task, the right skill changed the result.** On task 12 the passes follow which skill
  was loaded, not the hint alone.
- **It doesn't rescue the hard tasks.** Task 08 and task 21 still fail.
- **The hint is part of the treatment.** Text that tells an agent to load skills and follow them
  may help by itself. This arm doesn't separate that from the skills' content; a hinted arm
  without the plugin would.
- **Size.** Three runs on four tasks, as before: an illustration, not a measurement.
