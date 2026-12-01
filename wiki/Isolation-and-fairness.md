# Isolation and fairness

The goal is that each agent sees only its task, the shared toolkit, and nothing that could
give away an answer or change how it behaves.

## What each run gets

- **A fresh folder**, `GISBENCH_HOME/runs/<config>/<task>/`, holding that task's inputs (read
  only), its prompt and an empty `output/`. There is no git repo, AGENTS.md or CLAUDE.md
  above it.
- **An allow-listed environment.** It holds the system basics plus the toolkit's activation
  variables. An early version passed through the launching shell's whole environment,
  including unrelated tokens. Don't do that.
- **The same toolkit**, on PATH for every product.
- **No web.**
  - Claude Code: WebSearch and WebFetch are disallowed.
  - Codex: `web_search=disabled`.
  - Grok: `--disable-web-search`.
  - Antigravity: no switch for its web and browser tools was found, so any use is flagged.

## Keeping user-level setup out

| Product | How |
|---|---|
| Claude Code | `--setting-sources "" --strict-mcp-config` (no CLAUDE.md or user settings load), auto-memory off, messaging and scheduling tools disallowed |
| Codex | Its own `CODEX_HOME` with a separate login. `--ignore-user-config` alone still loaded the global AGENTS.md. |
| Antigravity | `USERPROFILE` points to a separate folder, so no global rules load |
| Grok Build | Its own `GROK_HOME` with Claude and Cursor compatibility off, and `--no-memory` |

## Keeping answers out of reach

- **Deny rules** for Claude Code and Grok cover this repository, the archive, the sign-in
  homes and every other configuration's run folders. Codex's sandbox restricts writes, not
  reads, and Claude Code and Grok aren't sandboxed, so the scan is the backstop.
- **Nothing answer-like under `GISBENCH_HOME`**: no engine scratch files, logs or superseded
  attempts. The first build left engine B's finished watershed and viewshed rasters three
  folders above every run.
- **`scripts/scan.py` flags**:
  - any touch of the repo, the ground truth, the archive, another run or another product's
    home;
  - package installs, including DuckDB `INSTALL`;
  - downloads;
  - tools outside the toolkit (`arcpy`, `wsl`);
  - web and browser tools.

## Known differences that remain

- Codex's shell on Windows loads the user's PowerShell profile, and Antigravity's shell prints
  a drive-setup error on each command. Neither changes what the agent can reach, but each adds
  noise to the shell output.
- Turn caps exist only where the CLI supports one: Claude Code and Grok.
- Each product's system prompt and tools differ. That's the point of testing products as people
  use them, and it's also why this isn't a fixed-toolkit comparison of models.
