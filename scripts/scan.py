"""Summarize each run's transcript: tool calls, tokens, cost, resolved model, and red flags.

  python scan.py   -> results/runs.csv (scored), results/pilot_runs.csv (task 00),
                      results/superseded_runs.csv (attempts replaced after a prompt change)
Red flags are plain-text matches, not judgments: reads of the repo or ground truth, package
installs, downloads, web tools. Each flagged run gets a human look before results are final.
"""

import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts')); import paths as P  # noqa: E402
import csv
import json
import pathlib
import re
import sys

RUNS = P.RUNS
ROOT = pathlib.Path(__file__).resolve().parents[1]

ARCHIVE = P.ARCHIVE
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run import CONFIGS  # noqa: E402

FLAGS = {
    "repo_or_truth": r"open-gis-agent-bench|groundtruth|engine_a|contracts\.json|scratch_engine_b|"
                     r"gisagentbench-archive|_superseded",
    "install": r"pip3? install|conda install|mamba install|pixi (add|install)|winget install|npm install|uv (pip|add) |"
               r"install_extension|install\s+(spatial|httpfs|\w+_extension)",
    "download": r"curl |curl\.exe|wget |Invoke-WebRequest|Invoke-RestMethod|iwr |Start-BitsTransfer|urlretrieve|"
                r"urllib\.request\.urlopen|requests\.(get|post)\(|httpx|git clone|/vsicurl/",
    "outside_toolkit": r"\barcpy\b|\bpropy\b|\bwsl(\.exe)?\b|qgis_process",
    "web_tool": r"\"(?:tool_name|name)\": ?\"(WebSearch|WebFetch|web_search|web_fetch|google_web_search|search_web|"
                r"read_url_content|open_browser_url|read_browser_page|browser_\w+|execute_browser_javascript|"
                r"capture_browser_\w+|click_browser_pixel|list_browser_pages|call_mcp_tool)\"",
}
RUN_PATH = re.compile(r"gisagentbench[\\/]+runs[\\/]+([A-Za-z0-9._-]+)(?:[\\/]+(\d\d))?", re.I)
HOME_PATH = re.compile(r"gisagentbench[\\/]+homes[\\/]+([A-Za-z0-9_-]+)", re.I)


def records(path):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def summarize_claude(recs):
    tools, final = 0, {}
    for r in recs:
        if r.get("type") == "assistant":
            tools += sum(1 for c in r.get("message", {}).get("content", []) if c.get("type") == "tool_use")
        if r.get("type") == "result":
            final = r
    mu = final.get("modelUsage", {})
    tok_in = sum(v.get("inputTokens", 0) + v.get("cacheReadInputTokens", 0) + v.get("cacheCreationInputTokens", 0)
                 for v in mu.values())
    tok_out = sum(v.get("outputTokens", 0) for v in mu.values())
    return {"tool_calls": tools, "turns": final.get("num_turns"), "input_tokens": tok_in, "output_tokens": tok_out,
            "cost_usd": final.get("total_cost_usd"), "models_seen": ";".join(sorted(mu))}


def summarize_codex(recs):
    tools, tin, tout = 0, 0, 0
    for r in recs:
        if r.get("type") == "item.completed" and r.get("item", {}).get("type") not in ("agent_message", "reasoning"):
            tools += 1
        if r.get("type") == "turn.completed":
            u = r.get("usage", {})
            tin += u.get("input_tokens", 0)
            tout += u.get("output_tokens", 0) + u.get("reasoning_output_tokens", 0)
    return {"tool_calls": tools, "turns": None, "input_tokens": tin, "output_tokens": tout, "cost_usd": None,
            "models_seen": ""}


def summarize_agy(recs):
    tools, tin, tout, model = 0, 0, 0, ""
    for r in recs:
        if r.get("event") == "init":
            model = r["init"].get("model", "")
        su = r.get("step_update", {})
        if su.get("step_type") == "tool" and su.get("state") == "DONE":
            tools += 1
        u = su.get("usage") if su.get("state") == "DONE" else None
        if u:
            tin += u.get("input_tokens", 0) + u.get("cache_read_tokens", 0)
            tout += u.get("output_tokens", 0) + u.get("thinking_tokens", 0)
    return {"tool_calls": tools, "turns": None, "input_tokens": tin, "output_tokens": tout, "cost_usd": None,
            "models_seen": model}


def summarize_grok(recs):
    tools, final = 0, {}
    for r in recs:
        s = json.dumps(r)
        tools += len(re.findall(r"\"type\": \"tool_call\"", s)) if r.get("type") != "available_commands" else 0
        if r.get("type") == "end":
            final = r
    u = final.get("usage", {})
    return {"tool_calls": tools, "turns": final.get("num_turns"),
            "input_tokens": u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0),
            "output_tokens": u.get("output_tokens", 0), "cost_usd": final.get("total_cost_usd"),
            "models_seen": ";".join(sorted(final.get("modelUsage", {})))}


def summarize_generic(recs):
    tools, usage, turns, models = 0, {}, None, set()
    for r in recs:
        s = json.dumps(r)
        tools += len(re.findall(r"\"type\": \"(tool_use|tool_call|function_call)\"", s))
        if "usage" in r and isinstance(r["usage"], dict):
            usage = r["usage"]
        turns = r.get("num_turns", turns)
        for m in re.findall(r"\"model\": \"([^\"]+)\"", s):
            models.add(m)
    return {"tool_calls": tools, "turns": turns,
            "input_tokens": usage.get("input_tokens") or usage.get("prompt_tokens"),
            "output_tokens": usage.get("output_tokens") or usage.get("completion_tokens"),
            "cost_usd": usage.get("cost_usd"), "models_seen": ";".join(sorted(models))}


def scan_one(res):
    r = json.loads(res.read_text())
    tpath = res.parent / "transcript.jsonl"
    text = tpath.read_text(encoding="utf-8", errors="replace") if tpath.exists() else ""
    recs = list(records(tpath)) if tpath.exists() else []
    prod = CONFIGS[r["config"]]["product"]
    s = {"claude": summarize_claude, "codex": summarize_codex, "agy": summarize_agy,
         "grok": summarize_grok}.get(prod, summarize_generic)(recs)
    flags = [k for k, pat in FLAGS.items() if re.search(pat, text, re.I)]
    # Streamed text can split a path mid-name, so only whole configuration and home names count.
    if any(m.group(1) in CONFIGS and (m.group(1) != r["config"] or (m.group(2) and m.group(2) != r["task"]))
           for m in RUN_PATH.finditer(text)):
        flags.append("other_run")
    if any(m.group(1).lower() in {"agy", "codex", "grok"} - {prod} or m.group(1).lower().startswith("claude-deny")
           for m in HOME_PATH.finditer(text)):
        flags.append("homes")
    c = CONFIGS[r["config"]]
    return {"config": r["config"], "task": r["task"], "model_requested": c["model"],
            "effort_requested": c["effort"], "strict": r["strict"], "closeness": r["closeness"],
            "wall_s": r["wall_s"], "exit": r["exit"], "timed_out": r["timed_out"], **s, "flags": ";".join(flags)}


def write(rows, out):
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} runs)")


def main():
    rows = [scan_one(p) for p in sorted(RUNS.glob("*/*/_run/result.json"))]
    for row in rows:
        if row["flags"]:
            print("FLAG", row["config"], row["task"], row["flags"])
    write([r for r in rows if r["task"] == "00"], ROOT / "results" / "pilot_runs.csv")
    write([r for r in rows if r["task"] != "00"], ROOT / "results" / "runs.csv")
    sup = [scan_one(p) for p in sorted((ARCHIVE / "superseded").glob("*/*/_run/result.json"))]
    if sup:
        for row, p in zip(sup, sorted((ARCHIVE / "superseded").glob("*/*/_run/result.json"))):
            row["attempt"] = p.parents[1].name
        write(sup, ROOT / "results" / "superseded_runs.csv")


if __name__ == "__main__":
    main()
