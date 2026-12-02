# open-gis-agent-bench wiki

An open, early-stage benchmark for AI agents doing real GIS work, with exact answers and a
deterministic grader. It is inspired by GISAgentBench (arXiv 2608.01645) and not affiliated
with that paper.

## Start here

- [[Background]]: why this exists and what it borrows from the paper.
- [[Task design]]: how a task is built, and what makes one fair.
- [[Scoring]]: strict pass, closeness, and what the numbers can and can't say.
- [[Running the benchmark]]: setting up the toolkit, running agents, grading.
- [[Isolation and fairness]]: keeping agents away from answers and from user-level setup.
- [[Lessons learned]]: what went wrong while building the dev set, and how it was fixed.
- [[Results]]: both rounds, and the older-model experiments.
- [[Making it harder]]: current agents pass everything so far. What would make them fail? Ideas welcome.
- [[Roadmap]]: the hidden test set, more regions, a fixed-toolkit harness, and repeated runs.
- [[FAQ]]

## Status

- **Tasks:** 13 dev-set tasks on Utah public data, plus 3 harder round 2 prototypes. All
  answers are published.
- **Results:** six current agent setups passed all 16 tasks. Claude Haiku 4.5, an older and
  smaller model, passed 10 of 16. See [[Results]].
- **The open question** is how to write tasks that current agents fail. See [[Making it harder]].

Comments and help are welcome in [Discussions](https://github.com/buschbrian/open-gis-agent-bench/discussions).
