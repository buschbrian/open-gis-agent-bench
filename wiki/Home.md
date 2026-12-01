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
- [[Roadmap]]: the hidden test set, more regions, a fixed-toolkit harness, and repeated runs.
- [[FAQ]]

## Status

- Dev set: 13 tasks on Utah public data, with answers published.
- First run: six agent configurations, one run per task. It's in progress, and results will be
  posted once they've been checked.

Comments and help are welcome in [Discussions](https://github.com/buschbrian/open-gis-agent-bench/discussions).
