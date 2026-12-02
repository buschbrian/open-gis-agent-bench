# Making it harder: an open question

**The honest situation.** Six current agent setups passed every task we've written: 16
tasks across terrain, hydrology, remote sensing, overlay, joins, spatial statistics and
debugging. An older, smaller model (Claude Haiku 4.5) fails several of the same tasks in
exactly the ways they were built to catch. So the tasks can separate models; the current ones
just get them right.

We don't yet know how to write GIS tasks that current agents fail. This page gathers what
we've learned and what might work. **Ideas are very welcome:** comment in
[Discussions](https://github.com/buschbrian/open-gis-agent-bench/discussions) or propose a
task with the issue form.

## What didn't make tasks hard

- **Classic GIS traps.** Data in degrees, feet against metres, the Sentinel-2 offset,
  undissolved buffers, a mailing-city field that disagrees with the boundary, NoData, a burn
  scar labelled "dark area". Current agents check for these on their own.
- **Leaving out the method.** In round 2 we named no bands, thresholds, fill or flow-routing
  rules. Agents chose well-known methods and documented them.
- **Diagnosis.** A colleague's script with three planted bugs, each of which alone breaks the
  answer. All six setups found all three.
- **Longer chains**, at least as long as round 2's (watershed, then hypsometry, then longest
  flow path). These stayed well inside the 30-minute cap.

## Why this differs from the GISAgentBench paper

The GISAgentBench paper's best model passed about a third of its tasks. Our results can't be
compared with it, but the differences suggest where difficulty might come from:
- **Real questions leave things unsaid.** Our prompts state every rule that decides the
  answer. That is what makes the grading fair, but it also removes the hardest part:
  working out what the asker needs.
- **A fixed toolkit is harder than a full Python and GDAL stack.** The paper's agents worked
  through 128 fixed tools with a 50-step limit. Ours could write any code they liked.
- **The models changed.** The paper ran in July 2026, and the setups here are a generation
  newer. Opus 4.6, the paper's Claude model, also passed our NDVI task, so part of the gap may
  simply be the task set.

## Ideas to try

1. **Tasks where the right answer is "this can't be answered from this data".** For example:
   - the post-fire scene is mostly cloud over the burn;
   - the DEM doesn't cover the whole watershed;
   - the address list's ZIP codes contradict its cities.

   Grade whether the agent stops and says so instead of producing a number.
2. **Wrong metadata, not just missing metadata.** For example:
   - a layer whose `.prj` says one CRS while its coordinates are in another;
   - a raster whose NoData value is set but wrong;
   - STAC metadata that disagrees with the pixels. We found a real case: Earth Search's older
     Sentinel-2 COGs list an offset that has already been applied.
3. **Ambiguity with a cost.** For example: two defensible readings of the question, where one
   is much more useful to the asker given context in the prompt. Grade whether the agent picks
   that one or asks.
4. **Much longer work.** For example: hours of work across many layers, such as a full
   suitability analysis with ten criteria, or a county-wide hydrology build. Test whether
   agents stay consistent and finish.
5. **Scale.** For example: statewide parcels or address points, or a year of Sentinel-2
   scenes, where a naive approach runs out of memory or time.
6. **Outside the comfort zone.** For example: network analysis on real roads, geodesy and
   vertical datums (NAVD88 against the ellipsoid, US survey feet), LiDAR point clouds,
   historical maps, or real survey ground-to-grid conversions.
7. **Repeated runs.** For example: do all six setups pass the same task five times out of
   five? Consistency may separate them where a single pass doesn't.
8. **The paper's own harness.** For example: a fixed-toolkit harness with a step limit, to see
   whether current models still pass when they can't write their own code.

## Open questions for the community

- Is "current agents pass" a useful result in itself? Maybe this kind of GIS work is largely
  solved when the question is clear, and the remaining risk is in unclear questions and
  unchecked output.
- How do we grade tasks whose right answer is to push back, deterministically and without a
  judge model?
- Which real-world GIS tasks have you seen agents get wrong? Those are the best seeds for new
  tasks.
