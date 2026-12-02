# Roadmap

Nothing here is promised. Comments and volunteers are welcome in
[Discussions](https://github.com/buschbrian/open-gis-agent-bench/discussions).

## Near term

- Round 1 (13 tasks) and the round 2 prototypes (3 tasks) are done, with results posted.
  Every current setup passed. The next step is tasks that separate them; see [[Making it harder]].
- Add a task or two from contributors, following CONTRIBUTING.md.

## Hidden test set

- Tasks whose answers are never committed, scored on request.
- Open questions: who runs the scoring, how to keep the inputs public while the answers stay
  private, and how often to rotate tasks.

## More tasks

- Other regions and data sources outside Utah.
- Tasks from everyday work outside GIS teams, such as planning, public works, emergency
  management, and community questions.
- More hydrology and raster work, where the paper found the lowest pass rates.

## Better comparisons

- A fixed-toolkit harness like the paper's, so models can be compared on equal tools,
  alongside the product-as-used runs.
- Repeated runs to measure variance.
- Failure labels like the paper's (missing step, wrong order, wrong tool), assigned from
  transcripts with a written rubric.

## Tooling

- A QGIS-capable toolkit build on Windows. The conda-forge build tried here wouldn't start.
- Linux and macOS runners.
