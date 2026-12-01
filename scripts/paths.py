"""Where the benchmark keeps its working data. Set these once per machine.

GISBENCH_HOME     data snapshots, frozen task inputs, the toolkit env, agent run folders and
                  per-product sign-in homes. Default: ~/gisbench
GISBENCH_ARCHIVE  logs, scratch, superseded attempts and the run log. Keep it OUTSIDE
                  GISBENCH_HOME so agents working in run folders never sit next to it.
                  Default: <GISBENCH_HOME>-archive

Agents run inside GISBENCH_HOME/runs/<config>/<task>/. Nothing under this repository (which
holds the ground truth) or the archive should be reachable from there; run.py adds deny rules
and scan.py flags any touch.
"""

import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOME = pathlib.Path(os.environ.get("GISBENCH_HOME", pathlib.Path.home() / "gisbench")).resolve()
ARCHIVE = pathlib.Path(os.environ.get("GISBENCH_ARCHIVE", str(HOME) + "-archive")).resolve()
DATA = HOME / "data"
TASKS = HOME / "tasks"
RUNS = HOME / "runs"
HOMES = HOME / "homes"
ENV_MANIFEST = HOME / "env" / "pixi.toml"  # a copy of this repo's env/ (see the wiki's Running page)
WHITEBOX_SETTINGS = HOME / "env" / ".pixi" / "envs" / "default" / "Library" / "bin" / "settings.json"


def deny_path(p):
    """A Claude Code permission path for an absolute Windows or POSIX path."""
    return "//" + p.as_posix().lstrip("/")
