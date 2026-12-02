"""Side experiment, not part of the scored round: older or smaller models on one task.

  python run_older.py <task_id> [config ...]
Uses run.py unchanged, except that runs go to $GISBENCH_HOME/runs-older and every scored
run folder is also denied. Results: results/older_models.csv.
"""

import csv
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run as R  # noqa: E402

OLDER = {
    "older-claude-opus-4-6": {"product": "claude", "model": "claude-opus-4-6", "effort": "high"},
    "older-claude-haiku-4-5": {"product": "claude", "model": "claude-haiku-4-5", "effort": "high"},
    "older-codex-gpt-6.1-sol": {"product": "codex", "model": "gpt-6.1-sol", "effort": "high"},
    "older-agy-gemini-3.8-flash": {"product": "agy", "model": "gemini-3.8-flash-high", "effort": None},
    "older-grok-4.5": {"product": "grok", "model": "grok-4.5", "effort": "high"},
}
SCORED_RUNS = R.RUNS
R.RUNS = R.P.HOME / "runs-older"
R.CONFIGS.update(OLDER)
_deny = R.deny_rules


def deny_rules(cfg, shell_tools=("Bash", "PowerShell")):
    extra = [f"{t}(//{SCORED_RUNS.as_posix()}/**)" for t in ("Read", "Grep", "Glob")]
    extra += [f"{t}(*{SCORED_RUNS.name}\\*)" for t in shell_tools] + [f"{t}(*{SCORED_RUNS.name}/*)" for t in shell_tools]
    return _deny(cfg, shell_tools) + extra


R.deny_rules = deny_rules


def one(args):
    cfg, tid = args
    return R.run(cfg, tid, force=True)


if __name__ == "__main__":
    tid = sys.argv[1]
    cfgs = sys.argv[2:] or list(OLDER)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(one, [(c, tid) for c in cfgs]))
    out = R.ROOT / "results" / "older_models.csv"
    rows = []
    if out.exists():
        rows = [r for r in csv.DictReader(open(out, encoding="utf-8")) if not (r["task"] == tid and r["config"] in cfgs)]
    rows += [{"config": r["config"], "task": r["task"], "model_requested": r["model_requested"], "strict": r["strict"],
              "closeness": r["closeness"], "wall_s": r["wall_s"], "exit": r["exit"], "timed_out": r["timed_out"],
              "checks": "; ".join(f"{k}: {', '.join(v)}" for k, v in r["grade"]["files"].items())} for r in results]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
