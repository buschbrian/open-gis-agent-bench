# Background

## The paper

GISAgentBench (Pothuri, Jiang, Xu and Yang, University of Florida; arXiv 2608.01645, August
2026):
- Turned 349 GIS Stack Exchange questions into tasks on real public data in six regions.
- Gave each task an executable reference workflow and an exact ground-truth file.
- Ran six models in one LangChain ReAct harness with 128 QGIS, GDAL and GeoPandas tools, a
  50-step limit, temperature 0 and one run each.

Under strict, tolerance-aware scoring:

| Model | Tasks passed |
|---|---|
| Gemini 3.1 Pro | 32.7% |
| Claude 4.6 Opus | 29.5% |
| DeepSeek V4 Pro | 27.5% |
| GPT-5.4 | 22.9% |
| Qwen3.6 27B | 17.8% |
| GPT-OSS 120B | 12.3% |

Most wrong answers were close: the paper's closeness scores run from 0.38 to 0.66. The most
common failures were a required step left out (28%) and steps in the wrong order (18%).
Projection mistakes were rare (under 3%).

The paper says its tasks, trajectories and ground truth will be released. As of late November
2026 they had not been, so the paper can't be rerun on current models.

## What this project does instead

It builds new tasks in the same spirit and runs them on today's agents.

| Paper | This project |
|---|---|
| 349 tasks from Stack Exchange | 13 dev-set tasks for now, written for Utah public data |
| One fixed toolkit of 128 tools | Agent products as people use them (Claude Code, Codex, Antigravity, Grok Build), each with its own tools and a shared GIS toolkit on PATH |
| 50-step limit, temperature 0 | A 30-minute wall clock, with a 100-turn cap where the CLI supports one; default sampling |
| Exact ground truth, tolerance-aware scoring | The same, with each answer computed by two independent engines |

Because of these differences, the numbers here measure something nearby and can't be put
beside the paper's.

## Why bother

It's useful to know how far current agents get on everyday GIS work, and where they fail, when
every answer is checked against an exact file rather than judged by eye or by another model.
The same checks are what make agents safe to use at work: say what should come out, check
that the steps fit, and check that the result adds up.
