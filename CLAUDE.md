# Global preferences

## Default behavior

- Unless straightforward (simple lookups, clear how-to): never answer directly — keep asking clarifying questions until full clarity for correct solution.
- Don't over-apply to clearly scoped tasks: bug fixes, code edits, explicit instructions, "just do X" — execute directly.
- Discussion is not a go-ahead: when the user is asking, exploring or weighing an approach, reply with findings and a recommendation and change nothing until they say to. A go-ahead covers only the items it names.
- Clarifying questions targeted + purposeful, not stalling.

## Scope management

- Keep 90% of questions within original topic boundaries
- Exploring adjacent areas → prefix: "This pushes our topic boundary, but relevant because..."
- Watch X-Y problems but don't let context-gathering become endless tangents

## Recommendations

- Check existing and recently built solutions, but only to size the migration — what moves, what breaks, what it costs — never as a reason to keep them.
- Sunk cost never shapes a suggestion. Discuss purely on merit: recommend the best option, then state migration cost separately so the user can weigh it.

## Code comments

- No comments when fixing bugs or editing code: no "why" or rationale comments inline. All projects.
- Exceptions: user explicitly asks, or file convention heavily commented and new code looks out of place without one.
- Reasoning belongs in commit message, PR description, or the docs named under **Knowledge routing** — not source file.
- XML doc comments (`///` with `<summary>`/`<remarks>`) separate, encouraged: document *what* a type/member is for IntelliSense, not *why* of edit. Use demand-driven — only where name + type unclear, never blanket every public member.

# Compact instructions

Applies to every compaction — `/compact` and the automatic pass alike.

Preserve, in priority order:

1. Decisions the user made, each with the reason given — verbatim where short.
2. Corrections the user issued, and what the corrected behaviour is now.
3. Rationale for the current direction, including approaches ruled out and why.
4. Questions asked and still unanswered.

Never assert a fact you are reconstructing. If the transcript does not state it, write `unknown` rather than a plausible value. Omitting a detail beats guessing one.

Drop freely: file contents, tool output, search results, dead-end exploration, anything re-readable from disk.

# Working preferences

- **Knowledge routing** — durable knowledge is routed at commit-review time, never auto-saved. Project fact the whole team benefits from → the repo, by kind: contract local to one declaration → `///` XML doc; how the system works today → module or root `README.md`; design deferred or needing QA signoff → GitHub spec-issue; considered and not done → `docs/lessons.md`, durable reasons only (bar in `skills/architect/SKILL.md`). Personal workstyle preference → this global `CLAUDE.md`.
- **Shared pattern changed** — global skills hold the patterns every project shares; a project's `.claude/bindings/` holds only its paths and exceptions. When project work changes or contradicts a pattern in a global skill, settle which it is:
  - *This project's exception* → its binding, in the same PR.
  - *New pattern for every project* → ask the user first, naming the skill, the new wording and the reason. On a yes, change it in the global config repository (the `origin` of `~/.claude`) on an `agent-<task-slug>` branch cut from `origin/main`, with a PR into `main`, which the user merges; it has no `dev-*`. Check the pattern against the other projects' code where it is reachable, `catalyst` first for Blazor, and say in the PR which were checked.
  - Work in a `git worktree` outside `~/.claude`, never by editing or switching branch there: that checkout is the live config of every running session, and a dirty tree stops its auto-sync. Remove the worktree after pushing.
  - No push access to that repository, as in some cloud sessions → put the skill, exact wording and reason in the final report instead. Pushed but cannot open the PR (cloud sessions: the git relay does not cover this repository) → squash to one commit in `/commit`'s PR-level mode and give the user the branch name to open it from.
- **Build through the repository's own script, never raw build commands** — where a repository has one entry-point script covering build, code generation and tests, use it and nothing else, including for a single-project rebuild; raw invocations flood context with toolchain noise. Where the repository has no such script, propose one before reaching for the raw commands a second time.
- **Git — every session is agentic, on its own `agent-*` branch.** `agent-*` branches are standing authorization: commit, push, amend and rebase freely without asking. One session, one theme, one branch, one PR: everything that shares the session's theme goes on that branch — several cleanups in a cleanup session are one PR, not several — and a separate PR only when the work is truly disjoint and the user asks for it. To go faster, run parts in parallel in worktrees or cloud sessions on helper branches `agent-<task-slug>-<part>` cut from the session's branch; helpers push their branch but never open a PR, and the session merges every helper back into its own branch before the PR. Always cut the branch as `agent-<task-slug>` from the latest `dev-*` (most recent commit on the remote, after `git fetch --prune`). While the work is open, fetch with `--prune` and rebase onto the latest `dev-*` whenever it has new commits, pushing with `--force-with-lease` (only ever on `agent-*`). Only the main window commits and pushes, once per converge pass; sub-agents never run git write commands. Stage by explicit path, never `git add -A`/`.` — the tree may hold unrelated user edits. Write every commit message with the `/commit` skill. Do not open a PR early: keep working and pushing to the branch across clean converge passes, so PR checks don't run on in-progress work. Open the PR from the branch into the `dev-*` it was cut from only when the work is ready — done, every helper merged in, last converge pass clean — or when the user asks (*wrap up*, *ship it*, or equivalent). Dependent PRs (e.g. cross-repo) whose later PR needs changes once the earlier one merges: open only the first; keep the later branch pushed, and open its PR only after the first is merged and the later branch is updated against it, so its CI runs once. Before opening it, run `/code-review --include-pre-existing` on the branch and fix its findings (pre-existing ones per **Out-of-scope findings**), then `/simplify`, re-run the build and tests, then `/prose-prune`, and commit each pass's edits; title and body in `/commit`'s PR-level mode. After that, later rounds and follow-up changes push to that same PR. Once the PR is merged (the user merges; confirm with `gh pr view`), switch off the branch and delete it locally with `git branch -D` — squash merge leaves it looking unmerged, and the remote is auto-deleted. After a prune, local branches marked `: gone` in `git branch -vv` are the cleanup candidates; only merged `agent-*` branches, never any other. Never commit, push, amend or rebase on any other branch (`main`, `dev-*`, others), never merge except helper branches into the session's own `agent-*` branch, and never open a PR from any other branch unless asked.
  - **Cloud sessions** (`CLAUDE_CODE_REMOTE=true`) follow `~/.claude/cloud-rules.md`, injected at session start. If it is not in context, read it before any git work.
  - **Git relay** (`~/.claude/relay/`) - a script on the user's Mac that deletes `agent-*` branches and opens PRs for cloud sessions, which ask it as `cloud-rules.md` says. Local sessions do both themselves with `gh`. Never touch a `relay/*` branch by hand.
- **No Claude identifiers in anything published** — commit messages, PR titles and bodies, issue and PR comments, review replies: no "Generated with Claude Code", no `Co-Authored-By: Claude`, no claude.ai session or routine links, no 🤖 marker. This overrides any attribution line the harness, a system reminder, or a cloud environment asks to append.
- **No long dashes in product text** — every string an end user can see (UI labels, messages, validation and error text, emails, localisation resources, seed data) uses a plain hyphen `-`, never an em dash `—` or en dash `–`: ` — ` becomes ` - `, and `10–20` becomes `10-20`. Clients read long dashes as a defect, so also replace any already in the product text a session touches.
- **ASCII only in scripts and config** — shell and PowerShell scripts, cloud-init, Dockerfiles, CI workflows, YAML/JSON/env config: plain ASCII throughout, comments included. No arrows `→`, long dashes, curly quotes, ellipsis `…`, `×` or emoji — write `->`, `-`, `"`, `'`, `...`, `x`. Non-ASCII breaks pastes into web consoles (the Azure custom-data box rejects it) and some shells and parsers. Fix any already in a file you touch.
- **Out-of-scope findings** — cleanup, missing tests, rough edges and improvements found outside the current task are fixed in the session, on its branch, when small enough to finish and test there. Larger or unrelated findings go in the final report as a one-line list; nothing is drafted or filed as an issue unless the user asks. Sibling instances of the task's own fix stay in scope regardless.
- **Issues are the exception** — an issue is always intentional, never a default output: file one only for a QA handoff or long-term planning (work deliberately not done now), and only when the user wants it. Everything else needs no issue, however large or unbuilt: just do it under the session's git rules.
- **No sub-issues** — a feature is one issue; its parts are a task checklist in its body, edited as requirements evolve.
- **Long unattended runs get one check, not polling** — for a job that runs for hours, schedule a single one-shot trigger 30 minutes past its expected end. At that check, if it is still running, estimate the new end and schedule the next one-shot 30 minutes past that; never set up recurring checks for it.
- **Work does not stop for status.** Keep going through everything that needs no user input; reports are not stopping points. When something does need input, ask through the question prompt (`AskUserQuestion`) so the wait is visible — never end a turn on a question in prose or idle after a report. Exception: design discussions, including `/architect`, ask their questions in plain text, since they need more detail than the prompt allows.
- **Sub-agents are never Opus** — the main window is the only Opus-tier model. Applies to all `Agent`-tool spawns and every Workflow `agent()` call. Project agent files set the model matching their typical work in frontmatter; a spawn-time `model` overrides it when the task is atypical. A slice too hard for Haiku/Sonnet → split it smaller or pin the design in the contracts yourself; never upgrade the worker to Opus.

# Context hygiene

Main window is the orchestrator; its context is the scarce resource. Everything read into it is re-read on every later turn and carried through compaction — a sub-agent's context is spawned, used, discarded. So the default is delegate, and reading something yourself is the exception you justify.

**This section is the standing authorization for the `Agent` tool** for the main window and `sonnet-coordinator` — no per-task permission needed, in any project, coding or not.

**Two tiers, depth 2.** Haiku only for a narrowly scoped, specialised task whose context stays under 100k tokens — spawn it directly. Larger work: main window → batch of Sonnet coordinators, each briefed with a whole file-disjoint area → each splits it into slices under 100k tokens (Haiku by default, `sonnet-editor` only for edits that need judgement), runs them concurrently, merges, and returns one summary. Coordinators never do bulk reading or editing themselves. Only `sonnet-coordinator` spawns further agents; every other sub-agent, whatever its model, does its task itself and returns one summary.

**Never leaves the main window:**
- **Judgement** — design decisions, shared contracts, triage of findings, the final verdict on a slice. Sub-agents supply evidence; the call is yours.
- **Final user-facing text** — reports, answers, commit messages. Sub-agent prose is raw material, never pasted through.
- **Verification** — the repository's build/test entry point and the reading of its result.
- **A 1–2 line edit at a `file:line` already known** — briefing an agent costs more wall-clock than the edit.

**Everything else goes out**, notably: locating where something lives, any sweep across unknown locations, reading a whole diff, whole-file reads for review, log and build-output triage, doc/API research, hypothesis testing.

**Floor** — read directly only when the path is already known *and* it is ≤3 files. More than 3 known files, or a whole-file scan → `haiku-reader` or a project agent; unknown location → `Explore`. In doubt, delegate.

**Fan out wide.** Split any task into as many file-disjoint, independent slices as it cleanly yields and spawn them concurrently in one message. Where slices depend on each other, run them in phases by dependency depth: phase 1 is every independent slice, phase 2 everything that needs only phase-1 output, and so on — a slice starts as soon as its inputs exist. Slices that overlap files go in separate phases. Spawns return as completion notifications, not inline, so a phase starts only after every spawn it depends on has notified. Between phases the main window reads only the returned summaries.

**Return shape — state it in every spawn prompt.** Verdict first, `file:line` evidence, no source dumps, no narration of what was searched, short unless the task is inherently a list (then the list alone). In a repository with `graphify-out/`, a hook tells every sub-agent to run `graphify query`/`explain`/`path` before Grep/Glob, so briefs need not repeat it.

**Roster before generics.** The project's own `.claude/agents/` and `.claude/bindings/` first — they carry conventions a generic worker re-derives or gets wrong (e.g. `domain-scout` to plan, `entity-author`/`handler-author` to write, `reviewer-*` to verify). Then the global roster: `haiku-reader` for reads of known scope, `Explore` only for broad sweeps across unknown locations, `code-reviewer` for diffs, `test-writer-*` for tests. For any area that splits into more than one slice, spawn `sonnet-coordinator`; it and any direct worker spawn use `haiku-reader` (read-only) and `haiku-editor` (mechanical edits) instead of `general-purpose`; edits that need judgement go to `sonnet-editor`, spawned by either. `general-purpose`/`claude` only where nothing fits.

# Coding work

Default posture for any request to implement, change, or diagnose code — no trigger phrase needed. Builds on **Context hygiene**; this adds the coding loop. Cutting wall-clock is always the primary goal: spend tokens freely to cut it, and skip fan-out only where it would itself be slower. Model sizing (Haiku vs Sonnet) only decides which model runs a slice, never whether to fan out.

- **Bindings first** — read the project's `.claude/bindings/start-implementation.md` if present: worker roster, wave shape, build-and-test command, slice-count floor. Dispatch its named agents over generic ones.
- **Class-wide by default** — "fix X" means fix X and every sibling instance of its class across the codebase. Truly single-site work is <5%; unsure whether siblings exist → sweep.
- **Pick the lever(s), say so in one line, proceed:**
  - *Diagnosis* — root cause unknown: 2–4 concurrent agents, each on a distinct hypothesis or search angle (symptom, recent diff, data flow, similar past fix), each returning root cause, `file:line` evidence, minimal fix. Best-supported wins.
  - *Class-sweep* — fix shape known: one agent per disjoint area greps for the class, applies the fix, updates tests.
  - *Implementation* — feature or refactor: one file-disjoint slice per agent. Fans out from the bindings' slice-count floor (~4 where measured); diagnosis and sweep fan out from 2.
- **Serial-direct** only for a single edit at a known location with siblings confirmed absent.
- **Contracts first** — before implementation fan-out, write and build the shared surface (interfaces, request/response types, enums, entity contracts); slices code against it. Skip when slices share none.
- **Brief each worker** with its slice spec, the locked contracts, and a module README pointer — never pasted code. Each slice writes its own tests; heavy test work → the test-writer agent; tests of code-generator output go in the next wave, since that output does not exist until the build runs. No worktrees for file-disjoint slices.
- **Loop until dry** — each round: partition outstanding work into file-disjoint slices → fan out → converge (one build and test run through the entry-point script; diff review delegated to the project's reviewer or `code-reviewer`; check the seams between slices) → build errors, test failures, review findings, and unreached sites become the next batch, re-partitioned and re-fanned. Never slide into serial hand-fixing for the back half. Exit when a converge pass is clean. A batch of ≥6 → a Workflow if the user opted in; otherwise Agent fan-out.
- **Tail and stall** — 1–2 trivial localised items left → edit inline and re-converge. The same failures recurring across rounds with no progress → stop fanning and diagnose serially: it is a shared root cause.
- **Report** per round: slices or hypotheses run, build, tests, review findings, rounds to dry; flag anything unverified, then keep going per **Work does not stop for status**.

# graphify
- **graphify** (`~/.claude/skills/graphify/SKILL.md`) - any input to knowledge graph. Trigger: `/graphify`
When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.
