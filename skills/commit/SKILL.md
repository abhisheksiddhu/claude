---
name: commit
description: >
  Generate a commit message in the user's personal terse style, kept approachable for stakeholders. Conventional Commits, small by
  default, flat unwrapped body lines, scope = module/area name never a project name. Use for every commit message, and for PR titles and bodies.
---

Write the commit message terse, exact and approachable. Conventional Commits. Why over what.

**Default is subject line only.** A body is the exception, not the norm. The recurring complaint is size: bodies come out far longer than wanted. When in doubt, ship the subject alone — a message that is too short is a smaller failure than one nobody reads.

Diff size does not justify a body. A 40-file refactor with an obvious purpose is still subject-only.

Large diff (more than a few files or a few hundred lines): a Haiku sub-agent reads it and returns the facts the message needs (modules touched, behaviour changes, qualifying facts); the main window writes the message.

## Tone
Agents read these messages too, so keep the technical facts. Within that, lead with the user-visible effect where there is one, and prefer plain verbs over jargon when the technical term adds nothing. Length rules unchanged.

## Subject line
- `<type>(<scope>): <imperative summary>` — `<scope>` optional
- Types: `feat`, `fix`, `refactor`, `perf`, `docs`, `test`, `chore`, `build`, `ci`, `style`, `revert`
- Imperative mood: "add", "fix", "remove" — not "added", "adds", "adding"
- ≤100 chars soft target, no hard cap. No trailing period
- Match the project's capitalisation convention after the colon
- **Scope is a module/area name** (`config`, `review`, `auditor`) — NEVER a project/`.csproj` name (`webhost`). Omit scope if no clean module fits

## Body — the exception

Before writing one, name the specific fact the body carries that the subject and the diff cannot. No such fact → no body.

Qualifying facts, and nothing else: a *why* a reader could not infer from the diff, a breaking change, a migration step, a security fix's impact, a revert's cause, an issue reference. Breaking changes, security fixes, data migrations and reverts always get a body — never compress them to subject-only.

Does NOT qualify: what changed (the diff says), which files were touched, a list of the new types/methods/flags, how the change works, restating the subject at length, "this improves X".

- **Hard cap: 2 sentences, ~40 words.** Exceeding it means the extra material did not qualify — cut it, do not reflow it
- **One paragraph. No bullets** unless the user asks or there are genuinely 3+ independent breaking changes
- **NO line wrapping.** One paragraph per line, however long. Never soft-wrap at 72 — flat lines, matches the user's markdown style
- **Terse ≠ vague.** Squeeze words, not facts. On a small or bug-fix diff every concrete identifier (type/field/container name, root-cause mechanism) survives; only filler dies. On a large diff the facts are the why plus at most one load-bearing seam — never a per-file inventory or enumerated sibling changes
- Issue references go last, on their own line: `Closes #42`, `Refs #17`

## PR-level message

For a PR title and body, and for the single squashed commit a cloud session hands over (GitHub turns it into the PR). It overrides the subject-only default, the length cap and the no-bullets rule above; everything else still applies. An ordinary commit never uses this mode, whatever its size.

The reader has not seen the diff and cannot infer a large one, so the body says what changed at the level of behaviour, and why.

- **Opening**: 1-2 sentences on why the change exists and its overall effect
- **Bullets**: one per distinct behaviour change or area, one line each, most important first. Scale to the number of distinct changes, not files: a single-purpose PR gets none, a 300-file one usually 5-10
- **Reviewer facts**: breaking changes, migrations, config or deploy steps, and where to look closely. Mechanical bulk gets one line with its rough size
- Small PR whose title says it all: title only
- Still banned: file inventories, rosters of types/methods/flags, "this improves X", AI attribution

```
feat(billing): move invoicing to per-tenant schedules

Tenants in different time zones were all invoiced at midnight UTC, so some received invoices dated the previous day. Each tenant gets its own schedule instead.

- Admins can set the billing day and time zone in tenant settings
- Failed invoice runs retry for 24 hours, then alert the tenant's admins
- Invoice numbers run sequentially per tenant
- Migration backfills every existing tenant to midnight UTC; run it before deploying the worker
- About 220 files are the mechanical `InvoiceJob` to `BillingRun` rename; review the scheduler closely

Closes #128
```

## Never goes in
- "This commit does X", "I", "we", "now", "currently" — the diff says what
- "As requested by…" — use a `Co-authored-by` trailer
- "Generated with Claude Code" or any AI attribution
- Emoji, unless project convention requires
- Restating the file name when the scope already says it

## Examples
Small fix:
```
fix(auditor): align Upload button height with Camera in evidence modal
```

Large feature:
```
feat(config): add single-entry org provisioning screens
```

Non-obvious why:
```
fix(sync): retry queue drain on 429 with jittered backoff

Upstream rate-limits per-tenant, not per-key, so parallel workers collided and starved the smallest tenants.

Closes #128
```

Breaking change:
```
feat(api): rename /v1/orders to /v1/checkout

BREAKING CHANGE: clients on /v1/orders must migrate to /v1/checkout. The old route returns 410.
```

## Boundaries
Only generates the message; the caller stages by path and commits.
