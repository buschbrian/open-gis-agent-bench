# Results

Full details are in [results/RESULTS.md](https://github.com/buschbrian/open-gis-agent-bench/blob/main/results/RESULTS.md).
Each task ran once per configuration, with strict, deterministic grading.

## Round 1: the 13 dev-set tasks (2026-11-30)

**All six current setups passed all 13 tasks: 78 of 78 runs.**

| Setup | Strict | Wall time, 13 tasks |
|---|---|---|
| Claude Code · Opus 5.5 | 13 of 13 | 8 min |
| Claude Code · Sonnet 5.5 | 13 of 13 | 22 min |
| Codex · GPT-6.2 Sol | 13 of 13 | 15 min |
| Codex · GPT-6.2 Astra | 13 of 13 | 12 min |
| Antigravity · Gemini 4 Neon | 13 of 13 | 55 min |
| Grok Build · Grok 4.7 | 13 of 13 | 97 min |

Checks behind that result:
- **Independent work.** On the watershed, every agent's polygon is identical to the others
  (same tool, same DEM). Where methods differ, answers differ slightly but stay within
  tolerance.
- **No leaks.** No transcript reaches another run, the answers, or the web.
- **Tolerances aren't doing the work.** All 78 still pass at the tightest tolerances used
  while building the tasks.

**The one real failure** came before the final wording. Task 03 first asked about "K-12
schools", on a layer that also holds pre-K and placeholder records. One agent read it the way
a practitioner might and was wrong in 54 of 251 tracts, even though its closeness score was
0.96. The prompt was fixed, every configuration reran, and both attempts are reported.

## Side experiment: older and smaller models

**Task 12 (NDVI from Sentinel-2):**
- Claude Opus 4.6, the paper's own Claude model, passed, as did GPT-6.1 Sol and Grok 4.5.
- Claude Haiku 4.5 failed. It skipped the Sentinel-2 offset and still described its numbers
  as surface reflectance.

**All 13 tasks:** Haiku 4.5 passed 9.
- **Task 08:** it called WhiteboxTools with the wrong flags, wrote its own flow routing, and
  delivered a 0.15 km² "watershed" against the true 128 km², which it called "Perfect!"
- **Task 02:** it read `WAY` as part of a street name.
- **Task 05:** it listed stacked parcels twice.

## Round 2: three harder prototypes (2026-12-02)

| Setup | 21 dNBR burn severity | 22 Watershed, hypsometry and longest flow path | 23 Diagnose a broken script | Wall time, 3 tasks |
|---|---|---|---|---|
| Opus 5.5 | pass | pass | pass | 5.7 min |
| Sonnet 5.5 | pass | pass | pass | 5.3 min |
| GPT-6.2 Sol | pass | pass | pass | 9.3 min |
| GPT-6.2 Astra | pass | pass | pass | 8.2 min |
| Gemini 4 Neon | pass | pass | pass | 26.8 min |
| Grok 4.7 | pass | pass | pass | 52.6 min |
| Haiku 4.5 (older) | fail | fail (hit the 30-minute cap) | pass | 32.5 min |

These prompts name no method: no bands, thresholds, fill or flow-routing rules. Even so,
every current setup:
- applied the Sentinel-2 offset;
- knew the USGS (Key and Benson) burn-severity thresholds;
- noticed that the scene classification labels the burn scar as "dark area" and kept it;
- built the watershed and longest flow path without being told to fill sinks;
- found all three bugs planted in the colleague's script.

**What separated the setups was time:** 5 minutes for Opus 5.5 and Sonnet 5.5 against 53 for
Grok 4.7 on the same three tasks. Correctness didn't separate them.

## Side experiment: a GIS skill pack (2026-12-10)

Does a published skill pack help? Haiku 4.5 and Grok 4.7 ran tasks 02, 08, 12 and 21 three
times each, with and without TerraLab's
[geoai-skills](https://github.com/TerraLabAI/geoai-skills) (15 skills, commit fa3d4f7).

| Agent | Strict passes, without / with | Runs that opened a skill | Total minutes, without / with |
|---|---|---|---|
| Haiku 4.5 | 1 of 12 / 1 of 12 | 1 of 12 | 76 / 65 |
| Grok 4.7 | 12 of 12 / 12 of 12 | 12 of 12 | 103 / 104 |

- **Haiku rarely reached for the skills.** They loaded every time, but Haiku opened them in
  one run, and that run still failed. Its other differences between the two arms are
  run-to-run noise.
- **Grok opened relevant skills in every run,** such as remote-sensing for the Sentinel-2
  tasks. It already passes these tasks, so the skills had nothing to fix.
- **Pass counts didn't change.** A skill pack helps only if the agent uses it, and here the
  model that needed help mostly didn't.

**Follow-up: naming the skills.** A third Haiku arm added one paragraph to every prompt. It
named all 15 skills and told Haiku to load the ones that apply.

| Haiku 4.5 arm | Strict passes | Runs that opened a skill | Total minutes |
|---|---|---|---|
| Skills loaded, not named | 1 of 12 | 1 of 12 | 65 |
| Skills loaded and named | 3 of 12 | 12 of 12 | 111 |

- **Naming them changed behaviour.** Haiku loaded three or four skills before starting, every
  run.
- **Task 12 is where it showed:** 0 of 3 became 2 of 3. Both passing runs loaded
  remote-sensing, which explains the Sentinel-2 reflectance offset, and applied it. The run
  that failed loaded a stub that points to remote-sensing, and didn't follow it.
- **Tasks 08 and 21 still failed,** and task 02 stayed at 1 of 3.
- **The prompt is part of the treatment.** This arm can't separate the instruction from the
  skills' content. A hinted arm without the skills would.

**Runner note:** on task 08, Haiku stopped every Python process on the machine, including
the benchmark runner. Later runs block process-kill commands. Full details are in
[RESULTS.md](https://github.com/buschbrian/open-gis-agent-bench/blob/main/results/RESULTS.md).
