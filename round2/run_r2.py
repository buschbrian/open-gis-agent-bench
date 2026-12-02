"""Round 2: tasks 21 to 23 on the six current configurations plus Haiku 4.5, two at a time.

  python run_r2.py      (system Python)
Current configurations run through run.py into $GISBENCH_HOME/runs; Haiku runs through
run_older.py into $GISBENCH_HOME/runs-older. Logs: $GISBENCH_ARCHIVE/logs/r2_<config>.log
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
LOGS = P.ARCHIVE / "logs"
IDS = "21,22,23"
QUEUE = ["claude-opus-5-5", "codex-gpt-6.2-astra", "codex-gpt-6.2-sol", "agy-gemini-4-neon-high",
         "claude-sonnet-5-5", "grok-4.7", "older-claude-haiku-4-5"]


def stream(cfg):
    LOGS.mkdir(parents=True, exist_ok=True)
    if cfg.startswith("older-"):
        code = (f"import sys; sys.path.insert(0, r'{SCRIPTS}'); import run_older as O\n"
                f"for t in '{IDS}'.split(','): O.R.run('{cfg}', t, force=True)")
        cmd = [sys.executable, "-I", "-c", code]
    else:
        cmd = [sys.executable, "-I", str(SCRIPTS / "run.py"), cfg, IDS]
    with open(LOGS / f"r2_{cfg}.log", "a", encoding="utf-8") as log:
        subprocess.run(cmd, stdout=log, stderr=log)
    return cfg


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        for cfg in pool.map(stream, QUEUE):
            print("finished", cfg, flush=True)
