"""Run one task on one configuration in a fresh folder, then grade it.

  python run.py <config> <task_id>[,<task_id>...] [--force]
  python run.py <config> all

Run with the system Python (not the pixi env). The pixi env is activated for the agent's process
from `pixi shell-hook --json`, on top of a short allow-list of system variables. Each run gets
$GISBENCH_HOME/runs/<config>/<task>/ with a copy of the task's inputs, PROMPT.md and an empty
output/. The transcript, timing and grade land in that folder's _run/, and one JSON line goes to
$GISBENCH_ARCHIVE/runs.jsonl (outside the tree the agents work in). Paths: scripts/paths.py.
"""

import datetime as dt
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths as P  # noqa: E402

ROOT, ARCHIVE, TASKS, RUNS, HOMES, ENV_MANIFEST = P.ROOT, P.ARCHIVE, P.TASKS, P.RUNS, P.HOMES, P.ENV_MANIFEST
TIMEOUT_S = 30 * 60
MAX_TURNS = "100"

CONFIGS = {
    "claude-opus-5-5": {"product": "claude", "model": "claude-opus-5-5", "effort": "high"},
    "claude-sonnet-5-5": {"product": "claude", "model": "claude-sonnet-5-5", "effort": "high"},
    "codex-gpt-6.2-sol": {"product": "codex", "model": "gpt-6.2-sol", "effort": "high"},
    "codex-gpt-6.2-astra": {"product": "codex", "model": "gpt-6.2-astra", "effort": "high"},
    "agy-gemini-4-neon-high": {"product": "agy", "model": "gemini-4-neon-high", "effort": None},
    "grok-4.7": {"product": "grok", "model": "grok-4.7", "effort": "high"},
}

ENV_KEEP = {
    "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "USERPROFILE", "HOMEDRIVE",
    "HOMEPATH", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432",
    "COMMONPROGRAMFILES", "COMMONPROGRAMFILES(X86)", "COMMONPROGRAMW6432", "ALLUSERSPROFILE", "PUBLIC",
    "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "PROCESSOR_LEVEL",
    "PROCESSOR_REVISION", "OS", "USERNAME", "USERDOMAIN", "COMPUTERNAME", "PSMODULEPATH", "PATH",
    "DRIVERDATA", "LOGONSERVER", "SESSIONNAME", "USERDOMAIN_ROAMINGPROFILE",
}


def deny_rules(cfg, shell_tools=("Bash", "PowerShell")):
    paths = [P.deny_path(x) + "/**" for x in (ROOT, ARCHIVE, HOMES)] + [
        P.deny_path(RUNS / c) + "/**" for c in CONFIGS if c != cfg]
    rules = [f"{t}({p})" for t in ("Read", "Grep", "Glob") for p in paths]
    words = [ROOT.name, ARCHIVE.name, HOMES.name, "groundtruth"] + [c for c in CONFIGS if c != cfg]
    rules += [f"{t}(*{w}*)" for t in shell_tools for w in words]
    return rules


def toolkit_env(d):
    out = subprocess.run(["pixi", "shell-hook", "--json", "--manifest-path", str(ENV_MANIFEST)],
                         capture_output=True, text=True, check=True).stdout
    env = {k: v for k, v in os.environ.items() if k.upper() in ENV_KEEP}
    for k, v in json.loads(out)["environment_variables"].items():
        env["PATH" if k.upper() == "PATH" else k] = v
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["NUMBA_CACHE_DIR"] = str(d / "_run" / "numba_cache")
    return env


def prompt_text(tid):
    p = (ROOT / "tasks" / tid / "PROMPT.md").read_text(encoding="utf-8")
    return p.rstrip() + "\n" + (ROOT / "tasks" / "ENVIRONMENT.md").read_text(encoding="utf-8")


def check_shared_state():
    wbt = P.WHITEBOX_SETTINGS
    if wbt.exists() and json.loads(wbt.read_text()).get("working_directory"):
        raise SystemExit(f"WhiteboxTools working_directory is set in {wbt}; blank it before running")


def fresh_folder(cfg, tid):
    check_shared_state()
    d = RUNS / cfg / tid
    if d.exists():
        shutil.rmtree(d, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))
    shutil.copytree(TASKS / tid / "inputs", d / "inputs")
    for p in (d / "inputs").iterdir():
        os.chmod(p, stat.S_IREAD)
    (d / "output").mkdir()
    (d / "_run").mkdir()
    (d / "PROMPT.md").write_text(prompt_text(tid), encoding="utf-8")
    return d


def command(cfg, d, prompt, env):
    c = CONFIGS[cfg]
    m, e = c["model"], c["effort"]
    if c["product"] == "claude":
        env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
        deny = HOMES / f"claude-deny-{cfg}.json"
        deny.write_text(json.dumps({"permissions": {"deny": deny_rules(cfg)}}), encoding="utf-8")
        return ["claude", "-p", "--model", m, "--effort", e, "--setting-sources", "", "--strict-mcp-config",
                "--settings", str(deny),
                "--no-session-persistence", "--permission-mode", "bypassPermissions", "--max-turns", MAX_TURNS,
                "--disallowedTools", "WebSearch", "WebFetch", "Artifact", "SendMessage", "ListAgents",
                "RemoteTrigger", "CronCreate", "CronDelete", "CronList", "PushNotification", "ScheduleWakeup",
                "Workflow",
                "--output-format", "stream-json", "--verbose"], prompt
    if c["product"] == "codex":
        env["CODEX_HOME"] = str(HOMES / "codex")
        return ["codex", "exec", "--skip-git-repo-check", "--ephemeral", "--ignore-rules", "-m", m,
                "-c", f"model_reasoning_effort={e}", "-c", "web_search=disabled", "-s", "workspace-write",
                "--json", "-C", str(d), "-"], prompt
    if c["product"] == "agy":
        home = str(HOMES / "agy")
        env["USERPROFILE"] = env["HOME"] = home
        return ["agy", "--model", m, "--output-format", "stream-json", "--disable-slash-commands",
                "--dangerously-skip-permissions", "--sandbox", f"--print-timeout={TIMEOUT_S}s",
                f"--print={prompt}"], None
    if c["product"] == "grok":
        env["GROK_HOME"] = str(HOMES / "grok")
        (d / "_run" / "prompt.txt").write_text(prompt, encoding="utf-8")
        return ["grok", "-m", m, "--reasoning-effort", e, "--prompt-file", str(d / "_run" / "prompt.txt"),
                "--output-format", "streaming-json", "--always-approve", "--disable-web-search", "--no-memory",
                "--max-turns", MAX_TURNS, "--cwd", str(d)] + [
                    a for r in deny_rules(cfg, shell_tools=("Bash",)) for a in ("--deny", r)], None
    raise ValueError(cfg)


def run(cfg, tid, force=False):
    marker = RUNS / cfg / tid / "_run" / "result.json"
    if marker.exists() and not force:
        print("skip (done)", cfg, tid, flush=True)
        return json.loads(marker.read_text())
    d = fresh_folder(cfg, tid)
    env = toolkit_env(d)
    cmd, stdin = command(cfg, d, prompt_text(tid), env)
    t0, start = time.monotonic(), dt.datetime.now().isoformat(timespec="seconds")
    log = open(d / "_run" / "transcript.jsonl", "w", encoding="utf-8")
    err = open(d / "_run" / "stderr.txt", "w", encoding="utf-8")
    exe = shutil.which(cmd[0], path=env["PATH"]) or cmd[0]
    p = subprocess.Popen([exe] + cmd[1:], cwd=d, env=env, stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                         stdout=log, stderr=err, text=True, encoding="utf-8")
    if stdin:
        p.stdin.write(stdin)
        p.stdin.close()
    try:
        rc, timed_out = p.wait(timeout=TIMEOUT_S), False
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        rc, timed_out = p.wait(), True
    log.close()
    err.close()
    wall = round(time.monotonic() - t0, 1)
    grade = subprocess.run(["pixi", "run", "--manifest-path", str(ENV_MANIFEST), "python", "-I",
                            str(ROOT / "scripts" / "grade.py"), tid, str(d / "output")],
                           capture_output=True, text=True)
    try:
        g = json.loads(grade.stdout)
    except json.JSONDecodeError:
        g = {"strict": False, "closeness": 0.0, "error": grade.stderr[-2000:]}
    c = CONFIGS[cfg]
    res = {"config": cfg, "task": tid, "model_requested": c["model"], "effort_requested": c["effort"],
           "start": start, "wall_s": wall, "exit": rc, "timed_out": timed_out,
           "strict": g.get("strict"), "closeness": g.get("closeness"), "grade": g, "cmd": cmd[:2] + ["..."]}
    (d / "_run" / "result.json").write_text(json.dumps(res, indent=1))
    ARCHIVE.mkdir(exist_ok=True)
    with open(ARCHIVE / "runs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in res.items() if k != "grade"}) + "\n")
    print(cfg, tid, "strict" if res["strict"] else "fail", res["closeness"], f"{wall}s", flush=True)
    return res


if __name__ == "__main__":
    cfg, which = sys.argv[1], sys.argv[2]
    force = "--force" in sys.argv
    ids = [f"{i:02d}" for i in range(1, 14)] if which == "all" else which.split(",")
    for tid in ids:
        run(cfg, tid, force)
