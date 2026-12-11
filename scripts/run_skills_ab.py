"""Side experiment: an agent with and without TerraLab's geoai-skills (commit fa3d4f7).

  python run_skills_ab.py [haiku|grok|haiku-named]     (system Python; default haiku)

The skills: git clone https://github.com/TerraLabAI/geoai-skills $GISBENCH_HOME/plugins/geoai-skills,
then git -C that folder checkout fa3d4f7.
Tasks 02, 08, 12 and 21: the four Haiku failed in ways the skills address. Three runs per
condition, so one lucky or unlucky run can't decide it. Uses run.py through run_older.py
unchanged, except that the "with" condition adds the pinned skills: --plugin-dir for Claude,
a copy in the run folder's .grok/skills for Grok
(both Grok arms pass --trust, which Grok needs before it reads project skills).
haiku-named is a third Haiku arm: the plugin loaded and HINT appended to the prompt, the same
text for every task. Runs go to $GISBENCH_HOME/runs-older/<config>/<task>; results to
results/skills_ab[_grok|_named].csv.
"""

import csv
import pathlib
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run_older as O

PLUGIN = str(O.R.P.HOME / "plugins" / "geoai-skills")
TASKS = ["02", "08", "12", "21"]
REPS = 3
AGENTS = {
    "haiku": ("ab-haiku-4-5", "claude", "claude-haiku-4-5", "", ("base", "geoai")),
    "grok": ("ab-grok-4-7", "grok", "grok-4.7", "_grok", ("base", "geoai")),
    "haiku-named": ("ab-haiku-4-5", "claude", "claude-haiku-4-5", "_named", ("named",)),
}
AGENT = sys.argv[1] if len(sys.argv) > 1 else "haiku"
PREFIX, PRODUCT, MODEL, SUFFIX, CONDS = AGENTS[AGENT]
SKILL_DIR = pathlib.Path(PLUGIN) / "skills"
SKILLS = (
    sorted(p.name for p in SKILL_DIR.iterdir() if p.is_dir())
    if "named" in CONDS
    else []
)
HINT = (
    "\n## Skills\n\nThe geoai-skills plugin is installed. Its skills are "
    + ", ".join(f"geoai-skills:{n}" for n in SKILLS)
    + ". Before you start, use the Skill tool to load each skill that applies to this task, and follow it.\n"
)
R = O.R
CFGS = []
for rep in range(1, REPS + 1):
    for cond in CONDS:
        name = f"{PREFIX}-{cond}-r{rep}"
        R.CONFIGS[name] = {
            "product": PRODUCT,
            "model": MODEL,
            "effort": "high",
            "plugin": cond != "base",
            "cond": cond,
            "hint": cond == "named",
        }
        CFGS.append(name)

_command = R.command
_deny_rules = R.deny_rules
# Haiku on task 08 ran Get-Process python | Stop-Process -Force, which killed this runner three times.
KILL_WORDS = [
    "taskkill",
    "tskill",
    "Stop-Process",
    "spps",
    "pkill",
    "killall",
    "kill -",
    "wmic",
]


def deny_rules(cfg, shell_tools=("Bash", "PowerShell")):
    return _deny_rules(cfg, shell_tools) + [
        f"{t}(*{w}*)" for t in shell_tools for w in KILL_WORDS
    ]


R.deny_rules = deny_rules


def command(cfg, d, prompt, env):
    cmd, stdin = _command(cfg, d, prompt, env)
    c = R.CONFIGS[cfg]
    if c.get("hint"):
        prompt = prompt + HINT
        (d / "PROMPT.md").write_text(prompt, encoding="utf-8")
        stdin = prompt
    if c.get("plugin") and c["product"] == "claude":
        cmd = cmd[:2] + ["--plugin-dir", PLUGIN] + cmd[2:]
    if c["product"] == "grok":
        cmd = cmd[:1] + ["--trust"] + cmd[1:]
        if c.get("plugin"):
            shutil.copytree(pathlib.Path(PLUGIN) / "skills", d / ".grok" / "skills")
    return cmd, stdin


R.command = command


def stream(cfg):
    return [R.run(cfg, t, force=False) for t in TASKS]


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [r for rs in pool.map(stream, CFGS) for r in rs]
    out = R.ROOT / "results" / f"skills_ab{SUFFIX}.csv"
    rows = [
        {
            "config": r["config"],
            "condition": R.CONFIGS[r["config"]]["cond"],
            "rep": r["config"].rsplit("-r", 1)[1],
            "task": r["task"],
            "strict": r["strict"],
            "closeness": r["closeness"],
            "wall_s": r["wall_s"],
            "timed_out": r["timed_out"],
            "checks": "; ".join(
                f"{k}: {', '.join(v)}" for k, v in r["grade"]["files"].items()
            ),
        }
        for r in results
    ]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(
            r["condition"],
            r["rep"],
            r["task"],
            r["strict"],
            r["closeness"],
            r["wall_s"],
        )
