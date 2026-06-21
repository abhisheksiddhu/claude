# Shared Claude Code config

Team-shared global Claude Code config, versioned as `~/.claude` itself. Cloned/adopted into `~/.claude` on each machine so hooks, agents, skills, harness settings resolve at expected paths.

## What lives here

- `agents/` — reusable sub-agents available in every project
- `skills/` — reusable skills available in every project
- `settings.json` — harness config: hooks, permissions, status line (hooks reference root scripts below by `~/.claude/...` path, so whole tree must live at `~/.claude`)
- `rules/*.local.md` — optional, gitignored, never shared: your machine-local instructions (see [Local instructions](#local-instructions))
- `hooks/`, `prune.sh`, `sync.sh`, `statusline-command.sh` — scripts wired by `settings.json`
- `CLAUDE.md` — global instruction defaults
- `cloud-rules.md` — git rules for cloud sessions only, injected at session start by `hooks/context-reminder.sh`
- `relay/` — git relay for cloud sessions, which cannot delete branches or open clean PRs. A session pushes a `relay/<id>` branch holding `request.md`; `relay.py serve` on one Mac checks the repos in `repos.txt` every 20 seconds, acts through that Mac's `gh`, and answers in `reply.md`. Start it with `/usr/bin/python3 ~/.claude/relay/relay.py install`, stop it with `uninstall`, log in `~/Library/Logs/claude-git-relay.log`

Project-specific agents/skills do **not** belong here — they stay in each project's own `.claude/`. On a name clash the project copy wins for agents, but for skills the global copy wins, so a project skill needs its own name.

## Delegation posture

The main window is an orchestrator, not a reader. Discovery, sweeps, diff reading, log triage and research are delegated to sub-agents; the main context keeps only decisions, contracts, verification results and the text you actually read. `CLAUDE.md` → **Context hygiene** carries the rules, including the delegation floor and the return shape every spawn prompt must state. Agents live in `agents/` here and in each project's `.claude/agents/`; project ones win on a name clash and are tried first.

## Install (teammates)

Claude Code already creates `~/.claude`, so you cannot clone over it. Adopt repo in place instead:

```bash
cd ~/.claude
git init
git remote add origin https://github.com/abhisheksiddhu/claude.git
git fetch origin

git reset --hard origin/main
```

The reset replaces your own `settings.json`. If you have customised it, copy it somewhere outside `~/.claude` first.

**What `git reset --hard` does here:** it replaces the repo's *tracked* files — `settings.json`, `CLAUDE.md`, `prune.sh`, `statusline-command.sh` — with the shared versions. That is the point: you are adopting the shared harness. Your **untracked** files are left alone — credentials (`.credentials.json`), `rules/*.local.md`, `projects/`, caches are all gitignored, so nothing personal or secret is touched.

### Local instructions

Instructions for one machine only go in `rules/<name>.local.md`. Claude Code loads them alongside `CLAUDE.md`; they are gitignored and survive every reset. `settings.json` has no per-machine equivalent: editing it makes the tree dirty, which stops auto-sync. Put anything the team should get in the shared files and push it.

### Updates

`sync.sh` runs on session start and keeps you current, so there is normally nothing to do. It checks the remote at most once every 24 hours and only moves a **clean** tree onto `origin/main`, including after `main` has been amended and force-pushed. If you have uncommitted edits to tracked files, or local commits that were never on `origin/main`, it prints one line and skips — so anyone customising the harness is opted out automatically, without setting anything. Cloud sessions are the exception: every start resets `~/.claude` to `origin/main`, dropping any local edits or commits there. `touch ~/.claude/.no-sync` opts out permanently.

A sync lands on the next start: the current session already loaded `settings.json` and the hook scripts, so restart Claude Code to pick up changes.

To update by hand — or to take an update that `sync.sh` skipped:

```bash
git -C ~/.claude fetch origin
git -C ~/.claude reset --hard origin/main
```

Fetch plus reset rather than `git pull`, since the shared branch is the source of truth and a plain pull turns any local drift in a tracked file into a merge conflict. Unlike `sync.sh`, this reset is not gated: it drops your local edits to tracked files. Keep machine-local instructions in `rules/*.local.md` and push anything meant for the team.

Runtime state, session transcripts, and secrets are gitignored — only shared config is tracked.

## Third-party skills

Skills vendored from external sources, copied into `skills/` rather than managed by Claude Code's plugin/marketplace system — do **not** appear in `/plugin` Marketplaces; updates come from source repo (re-run installer / `git pull` there), not plugin UI.

- `skills/graphify/` — third-party skill by Graphify-Labs — https://github.com/Graphify-Labs/graphify. Provides `graphify` CLI, `/graphify` trigger; `hooks/context-reminder.sh` injects `graphify:` context at session start, at sub-agent start and every 20 tool batches. `SKILL.md` is a hand-merged copy holding both the bash and PowerShell blocks, because this config is shared across OSes and cloud sessions. `graphify install` overwrites it with a version for the current OS only, dropping the other shell's blocks: after an update on any OS, merge the missing blocks back from the installed `graphify` package (`skill.md` has bash, `skill-windows.md` has PowerShell), then reapply the local edits: extraction subagents use `haiku-editor`, not `general-purpose`, and the sponsor link and Graphify Cloud section are removed. Update/remove via source repo; removing also means stripping graphify blocks from `CLAUDE.md` (and any project `CLAUDE.local.md`) plus the graphify text in `hooks/context-reminder.sh`.

## Credits

The commit skill is a derivative of the **caveman** Claude Code skill by Julius Brussee — https://github.com/JuliusBrussee/caveman — used and modified under MIT licence.

- `skills/commit/` — derived from upstream's `caveman-commit`, adapted to a team commit workflow (Conventional Commits, flat unwrapped body lines, scope = module/area).

```
MIT License

Copyright (c) 2026 Julius Brussee

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
