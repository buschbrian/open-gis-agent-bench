# Contributing

Thank you for helping. All kinds of help count: a comment in Discussions, a bug report on the
grader, a new task, or a new agent harness. You don't have to do GIS every day to help.

## Ways to help

- **Comment on the design** in [Discussions](../../discussions). Is a task fair? Is a tolerance
  too tight or too loose? What should a GIS agent benchmark measure?
- **Report a grading problem** with the "Grading problem" issue form. These are the most useful
  reports: a reasonable answer that fails, or a wrong answer that passes.
- **Propose a task** with the "Propose a task" form. You can start with only the question and
  the public data it needs; working out the rest can happen in the issue.
- **Add an agent or model** with the "Add an agent or model" form, then a pull request to
  `scripts/run.py`.

## What a finished task needs

Look at any folder in `tasks/` for an example.

1. **A prompt** (`tasks/NN/PROMPT.md`), written the way a practitioner would ask.
   - It names the inputs and spells out the deliverable exactly: file name, columns, CRS and
     units where they matter.
   - Every rule that decides the answer is written down. If two careful people could read the
     prompt differently, it isn't finished. (Task 03 changed after a model's reasonable
     reading of "K-12 schools" turned out not to be what the answer assumed.)
2. **An inputs recipe** in `scripts/prepare_inputs.py`. Use public data only, fetched by the
   scripts in `data/`, and add the frozen files' hashes to the manifest. Build in a real
   pitfall: mixed CRSs, unit traps, NoData, a field that tempts but misleads, or a step that
   must happen in order.
3. **Ground truth from two independent engines.**
   - Engine A goes in `groundtruth/engine_a.py`. Engine B goes in
     `groundtruth/engine_b/scripts/` and uses different software.
   - The engines must agree within tolerance. When they don't, fix the task before anything
     else.
   - Be aware that two engines built on the same GEOS, PROJ and GDAL can share a blind spot.
4. **A contract** in `tasks/contracts.json`: the key column and each value's tolerance.
   - Set tolerances from how far valid methods disagree. Check the common shortcuts too (default
     buffer segments, reprojecting a raster, a different slope algorithm). Valid shortcuts must
     pass, and the pitfall must still fail.
5. **Grader checks.** `python scripts/grade.py --selftest` must still pass: ground truth
   scores 1.0 against itself, and perturbed copies fail.

## Changing an existing task

- A prompt changes only to fix a real ambiguity.
- Every configuration that already ran the old text is rerun.
- Both attempts stay in the results.

## Keeping it fair

- Never commit credentials, tokens or private data. All inputs must be public.
- Agents must not be able to reach the ground truth, other runs, or the archive from their run
  folder. See the wiki's "Isolation and fairness" page.
- Everything committed here ends up public, and probably in future models' training data.
  Answers for any hidden test task are never committed.

## Style

- Keep code comments sparse.
- New Python should pass `ruff check` and `ruff format`. The first-round scripts don't yet, and
  a careful cleanup pull request that leaves every answer unchanged is welcome.
- In write-ups, report what was measured and say plainly what wasn't.

Please be kind and constructive; see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
