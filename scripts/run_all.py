"""Run every configuration's 13 tasks, at most two configurations at a time.

  python run_all.py            -> logs in $GISBENCH_ARCHIVE/logs/<config>.log
Each configuration runs its tasks serially; finished tasks are skipped (see run.py).
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
LOGS = P.ARCHIVE / "logs"
ORDER = ["claude-opus-5-5", "codex-gpt-6.2-sol", "claude-sonnet-5-5", "codex-gpt-6.2-astra",
         "agy-gemini-4-neon-high", "grok-4.7"]


def stream(cfg):
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / f"{cfg}.log", "a", encoding="utf-8") as log:
        subprocess.run([sys.executable, "-I", str(HERE / "run.py"), cfg, "all"], stdout=log, stderr=log)
    return cfg


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        for cfg in pool.map(stream, ORDER):
            print("finished", cfg, flush=True)
