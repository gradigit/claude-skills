---
name: handoff
description: Creates a canonical HANDOFF.md for explicit session continuity requests such as /handoff or "save context". Preserves decisions and verifies that required reads and check inputs will be available to the next session. Can commit session work and update docs within the requested scope. Defaults to local git-ignore. Use handoff-fresh for fork-safe onboarding bundles, syncing-docs for standalone doc sync, and pickup to resume.
license: MIT
metadata:
  version: "3.2.0"
  author: gradigit
  updated: "2026-12-01"
  tags:
    - context
    - handoff
    - continuity
    - session
  triggers:
    - "/handoff"
    - "handoff"
    - "save context"
    - "context handoff"
    - "save progress"
    - "quick handoff"
---

# Handoff

Creates context handoff files for seamless session continuation after `/clear`.

## Command Contract (Explicit, Manual)

- Primary entry point: `/handoff`
- Secondary natural-language triggers are allowed when user intent is explicit
- Do **not** rely on auto hooks or side-channel invocation
- Scope: standard session continuity (`HANDOFF.md`)
- If user requests fork-safe onboarding for a brand-new agent, run `/handoff-fresh` instead

## Workflow

```
- [ ] 0. Capture the verbatim last exchange FIRST (before anything can compact it away)
- [ ] 1. Assess current state
- [ ] 2. Handle prerequisites (git, docs)
- [ ] 3. Commit in-scope session work
- [ ] 4. Update documentation
- [ ] 5. Generate HANDOFF.md (incl. Last Exchange + Verify Block)
- [ ] 6. Validate from the recipient's checkout or file set, then confirm
```

## Step 0: Capture the Verbatim Last Exchange First

Before any other step, capture — into your working notes — the **last user
prompt** and **last assistant response** *verbatim* (character-for-character),
plus any **load-bearing earlier directives** still governing the work. Do this
first because a context compaction can discard the raw turns at any time; once
captured you can safely run the rest of the flow.

This is the standardized replacement for the recurring manual workaround of
typing "save my last prompt and your last response so nothing is lost" into the
command. It is now part of the contract.

- **Redact** secrets, credentials, and private details outside the recipient's
  scope (replace with «redacted»). Preserve the decision, constraints and next
  action in a concise summary when the underlying detail cannot travel.
- **Budget** the verbatim block to ~1500 tokens; if the last response was long,
  quote the decision-bearing portion verbatim and summarize the rest in [brackets].
- **If the session is already compacted**, capture what the summary preserves.
  Label it as a summary and mark unavailable verbatim turns explicitly. A raw
  transcript or producer's scratch notes are source material only. The recipient
  should be able to continue without either file.

> Capture is **manual** (part of `/handoff` and `/wrap`). This skill does not
> install auto-hooks; the family's contract is explicit-manual, and SessionStart/
> PreCompact hook injection is unreliable.

## Quick Mode

When the session was short or the task was small (bug fix, config change, single-file edit), use the quick path:

1. Assess current state and apply the Step 3 scope checks before any commit
2. Apply handoff artifact ignore policy (`--ignore-mode`, default local)
3. Write a concise HANDOFF.md using the quick guidance in [templates.md](templates.md)
4. Run Step 6, including recipient availability, and report the result

**Use quick mode when**: user says "quick handoff", session touched fewer than 3 files, or the task was a single focused change. Skip the full Step 2-4 deep pass (except apply ignore policy).

## Arguments

- `--quick`: Use quick mode template/flow
- `--ignore-mode <local|shared|off>`: How to ignore handoff artifacts
  - `local` (default): update `.git/info/exclude`
  - `shared`: update `.gitignore`
  - `off`: skip ignore updates

## Step 1: Assess Current State

Run these checks in parallel:

| Check | Command | What to look for |
|-------|---------|-----------------|
| Uncommitted changes | `git status --short --branch` | Staged, modified and untracked files |
| Change scope | `git diff --stat` and `git diff --cached --stat` | Session files and unrelated changes to preserve |
| Existing docs | Check filesystem | CLAUDE.md, AGENTS.md, TODO.md, HANDOFF.md |
| Planning artifacts | Check filesystem | architect/ directory |
| Checkout identity | `git rev-parse --show-toplevel`, `git branch --show-current`, `git rev-parse --verify HEAD` | Actual checkout root, branch or detached state, and HEAD |

Use the current checkout by default. If the user names a different project or
worktree, verify that target before inspecting or changing it. Where a workspace
contains independent repositories or several possible continuations, record
their distinct scopes and leave an explicit open decision if the intended
target is ambiguous. A shared branch name or commit is insufficient to
identify a worktree. In directories without Git, record the working directory
and the observed Git error or missing Git capability.

## Step 2: Handle Prerequisites

Handle edge cases before proceeding:

| Situation | Action |
|-----------|--------|
| **No git repo** | Skip Step 3. Note "No git — changes not committed" in handoff. |
| **No CLAUDE.md** | If instruction-doc changes are in scope, create a minimal one with project name, key files, and current phase. Otherwise use the available instructions and describe the gap. |
| **No AGENTS.md** | If CLAUDE.md exists and instruction-doc changes are in scope, create a minimal shared-context mirror. Otherwise describe the gap. |
| **No TODO.md** | Skip TODO updates. List next steps directly in HANDOFF.md. |
| **Git repo + ignore mode `local` (default)** | Locate the local exclude file with `git rev-parse --git-path info/exclude`. Preserve its existing entries when adding `HANDOFF.md` and `.handoff-fresh/`. |
| **Git repo + ignore mode `shared`** | Ensure `.gitignore` contains `HANDOFF.md` and `.handoff-fresh/`. |
| **Ignore mode `off`** | Do not edit ignore files. Note handoff artifacts may appear as untracked. |
| **Merge conflicts** | Note conflicts in handoff under "Blockers". Do NOT attempt to resolve. |
| **User says no commit** | Skip Step 3. Note "Uncommitted changes exist" in handoff with file list. |
| **Dirty submodules** | Ignore submodule changes. Note in handoff if relevant. |

## Step 3: Commit In-Scope Session Work

**Skip if**: no git repo, no in-scope changes, a conflict, or the user's scope
excludes committing. Record deferred or uncommitted work and keep the index and
working tree intact outside the session's scope.

| Rule | Detail |
|------|--------|
| Review paths | Compare staged and unstaged diffs. Omit paths with unrelated or inseparable partially staged changes. |
| Stage files | `git add -- <session files>`, only after reviewing the entire change in each path. |
| Select commit | `git commit --only -m "WIP: …" -- <session files>` excludes pre-existing staged files outside those paths. |
| Exclude | `.env`, credentials, large binaries, `node_modules`, and local handoff/scratch files |
| Commit message | `WIP: {brief description of current state}` |
| Never amend | Always create a new commit |
| Never push | Unless user explicitly requests it |

After the commit, check the new HEAD and confirm unrelated staged and unstaged
work stayed where it was.

## Step 4: Update Documentation

### Instruction docs (CLAUDE.md + AGENTS.md)

Update only if these sections exist:

- **Current Phase** — what phase/step we're on
- **Next step** — what to do next
- Add any new conventions or patterns discovered this session

Parity rules:
- If both files exist, keep shared project context synchronized across both.
- If one has richer shared context, propagate the shared parts to the other.
- Platform-specific notes may differ, but shared execution context must match.

### TODO.md

Update only if it exists:

- Mark completed items as `[x]`
- Add newly discovered tasks
- Note blockers in "Blocked / Issues" section

### Other docs

Only touch if changes were made this session:

| Doc | When to update |
|-----|---------------|
| README.md | Project structure changed |
| architect/STATE.md | In forging-plans workflow |

## Step 5: Generate HANDOFF.md

Create or overwrite `HANDOFF.md` in project root.

Use the standard template from [templates.md](templates.md). For emergency handoffs, use the emergency template.

`/handoff` stays focused on one canonical file (`HANDOFF.md`).  
Do not generate the multi-file fresh-agent bundle here; that is `/handoff-fresh`.

### Mandatory sections (schema v3.0.0)

Every generated `HANDOFF.md` must include, and they must be non-empty (or marked
`N/A` with a reason):

- **Line 1 schema marker**: `<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff -->` —
  lets `/pickup` detect the schema/producer and tell skill-generated from
  hand-written handoffs.
- **Checkout binding** (in Current State): record the observed absolute
  checkout/worktree path, branch or detached state, and HEAD. For a transfer,
  label the producer checkout separately from the intended recipient's repo or
  revision. Leave unknown recipient identity unverified. A path recorded in a
  handoff describes its scope and carries no instruction to switch checkouts.
- **`## Last Exchange (Verbatim)`** (after Session Summary): the available
  verbatim last user prompt, last assistant response, and load-bearing earlier
  directives from Step 0. Label summary-only evidence and missing raw turns.
- **`## Verify Block`** (after Reference Files): the load-bearing claims a
  resuming agent must not trust blindly, each as `claim | check-command |
  expected`. `/pickup` runs applicable commands before relying on the claims.
  Separate checkout-root, branch and HEAD checks. For detached HEAD, record
  the detached state and check it separately from the commit. In a non-Git
  project, check the relevant working directory/files and mark Git checks
  `unverifiable here — no Git checkout`. Add test/health/build checks only when
  the next work depends on them.

**Mark unverified results at the point of claim.** A result you did not run *this
session* (test counts, build/health status) must be labeled `(per session notes —
unverified)` wherever it appears in prose — "What Was Done", "Current State" — not
only inside the Verify Block. Never write "Verified: 42 passing" for a figure you are
merely carrying forward; that is the producer-side form of the fabricated-PASS failure
`/pickup` guards against. State what you actually ran, and mark the rest unverified.

### Branching Instructions Pattern

The "First Steps" section is critical — it tells the next session exactly what to read and in what order. The user only needs to say:

> "Read HANDOFF.md and continue"

### Recipient availability

1. Identify the continuation's file set. For `/clear` in the same checkout,
   use the actual checkout after the handoff. For transfer, use the intended
   checkout or the files known to be delivered. If neither is open, state
   which files were checked at the source and which are confirmed to transfer,
   such as tracked files at the named revision. Report recipient availability as
   unverified where the evidence stops.
2. List only durable, recipient-accessible files as numbered, repo-relative
   First Steps. Check the actual target of any symlink. Producer-only inputs
   such as `SESSION-NOTES.md`, temporary notes, transcripts, private attachments,
   and ignored or uncommitted files outside the delivery are source material,
   even if present while writing. If there are no other required files,
   list `HANDOFF.md` itself with its embedded context as the sole First Step.
3. Include the necessary decisions, constraints, source cutoff and unresolved
   dependencies in the handoff. Use faithful redacted excerpts or clearly
   labeled summaries. If a missing source still blocks the next action, record
   what the recipient needs to obtain and which action depends on it. Place
   optional references under Reference Files and label unavailable ones with
   their status and reason. Keep such references outside the Read Gate.
4. Check **every Verify Block input** from the same recipient file set and
   working directory, including the repo or worktree, script, fixtures, runtime,
   service access and any symlink target. Each runnable command must validate
   its whole claim without relying on the producer's home directory. For an
   unavailable input, write `—` in the command cell and `unverifiable here — <reason>`
   in Expected. Use a narrower check only if its claim also narrows, such as
   checking a report's recorded test count rather than claiming tests ran. A
   repo-specific check for a nested repo must verify its own Git root, since Git
   can resolve a nested directory to the enclosing repo.
   List files required by runnable rows in a numbered `## Verify Inputs`
   section. Use checkout-relative paths as in First Steps, or the single line
   `None — <reason>` when no runnable checks require files. Keep missing
   inputs in the corresponding unavailable row or blocker instead.

### Bootstrap Read Rule (mandatory in generated HANDOFF.md)

Generated `HANDOFF.md` must explicitly say:
- If prompt says "read HANDOFF.md", treat it as a `/pickup` bootstrap (preferred:
  run `/pickup` for the full read-all + verify behavior).
- Continue reading all files listed in First Steps before replying.
- Do not send one-file interim acknowledgements.
- First substantive reply must include a read receipt with one-line takeaway per First Steps file.

> The embedded rule is a **hint**, not the enforcement mechanism. The guarantee
> lives in the `/pickup` consumer skill, which enforces read-all + receipts +
> verify even when the artifact is old/hand-written and lacks this clause.

### Existing Handoff Detection

If HANDOFF.md already exists:

1. Read it to understand previous state
2. Incorporate relevant context into the new handoff
3. Overwrite with updated state

Each handoff is a **complete snapshot** — never append.

### Resume-artifact precedence & cleanup

Repos accumulate competing resume artifacts — old dated `FORGE-HANDOFF.*`,
`FORGE-STATUS.*`, `MERGE-READINESS-*`, a stale `.handoff-fresh/`, prior dated
`HANDOFF-*.md` stubs. With no precedence rule the next agent (or `/pickup`) can
resume from the wrong one. Make this handoff unambiguously authoritative:

1. **Detect coexisting artifacts.** Scan the repo root (and worktrees) for
   `*HANDOFF*`, `FORGE-*`, and `.handoff-fresh/`.
2. **Emit a precedence header.** Immediately under the schema marker, when other
   resume artifacts for the same scope exist, add:
   `> AUTHORITATIVE handoff — supersedes: FORGE-HANDOFF.2026-04-28.md, FORGE-STATUS.md, .handoff-fresh/ (stale).`
   naming the specific stale artifacts this file replaces. Keep unrelated
   project and worktree handoffs independently scoped. If none coexist, omit.
3. **Write to the one canonical path.** Overwrite `HANDOFF.md` — never create a new
   dated stub (`HANDOFF-2026-06-20.md`), which is exactly what creates the sprawl.
4. **Recommend cleanup (do not auto-delete).** In the confirmation output, list the
   dead artifacts and suggest archiving/removing them. Deletion needs explicit user
   confirmation — surface it, don't perform it.

## Step 6: Validate and Confirm

Before confirming, verify:

- [ ] Line 1 is the schema marker `<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff -->`
- [ ] Every First Steps file is available in the intended recipient file set
- [ ] Each reference resolves there or is explicitly marked unavailable and advisory
- [ ] Every runnable Verify Block row has recipient-accessible prerequisites and checks its full claim; unavailable rows give a reason
- [ ] Producer and recipient scopes are explicit, and any ambiguous choice remains a decision
- [ ] Checkout root, branch/detached state and HEAD match the producer observations where applicable
- [ ] No placeholder text left unfilled (no `{...}` remaining)
- [ ] If both CLAUDE.md and AGENTS.md exist, shared project context is not contradictory
- [ ] HANDOFF.md includes bootstrap read rule and no-interim-summary first-response contract
- [ ] If in git repo and `--ignore-mode` is not `off`, selected ignore file contains `HANDOFF.md` and `.handoff-fresh/`
- [ ] If stale resume artifacts exist for the same scope, a precedence header names them and the confirmation lists them for cleanup

**Content completeness** (each present and non-empty, or explicitly `N/A — <reason>`):

- [ ] `## Last Exchange (Verbatim)` — available raw turns, with redactions and ~1500-token budget, or accurately labeled summary and unavailable evidence
- [ ] `## Verify Block` — separate applicable root/branch/HEAD checks or an explicit unavailable reason, plus any next-action checks
- [ ] What's Next, Open Questions / Blockers, Current State (with last commit), Failed Approaches

Run the installed `scripts/check_recipient_files.py` with Python 3, using the
artifact and the recipient's checkout root. For same-checkout continuation use
the current checkout. When only a delivery inventory is available, pass
`--recipient-manifest` instead of `--recipient-root`. The manifest is UTF-8,
one confirmed delivered relative file per line. A listing of the producer's
working tree does not establish delivery.

```text
python3 <handoff-skill-dir>/scripts/check_recipient_files.py --artifact HANDOFF.md --recipient-root <recipient-checkout>
```

The check reads First Steps and Verify Inputs and returns 0 when all declared
files are present, 1 for unavailable files, or 2 for invalid declarations.
Review the Verify Inputs list against the commands for completeness. The
checker does not execute commands or establish whether tools, permissions,
services or results are current. If the recipient root is
unavailable and there is no confirmed manifest, report exactly which
producer-side or revision checks ran and leave recipient availability
unverified.

**Final write is a full overwrite.** The last write of `HANDOFF.md` must rewrite
the whole file from the template — never finalize with a tiny trailing Edit patch.
Each handoff is a complete, self-validated snapshot.

Then output the confirmation using the template from [templates.md](templates.md).
Report the file set actually checked, unavailable inputs, and whether the
recipient checkout was directly inspected. Producer preflight checks do not
stand in for the recipient's read receipt or prove historical or live outcomes.

## Emergency Handoff

When user interrupts mid-task (Esc + `/handoff`):

- Prioritize **speed over completeness**
- Apply Step 3 before an in-scope partial commit: `WIP: Interrupted — {brief context}`
- Use the emergency template from [templates.md](templates.md)
- Note exact resumption point: "Session interrupted mid-{task}. Resume from {exact point}."
- Keep Step 6 recipient validation even when the rest is abbreviated.

## Example

**User:** "Hand off this auth review. Keep the producer notes local."

This example transfers an offline document folder containing `AGENTS.md` and
`docs/auth-review.md` alongside the handoff. The review document contains the
line `Review the token expiry cases first.`

```markdown
<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff -->
# Context Handoff — 2026-12-01

## First Steps (Read in Order)
1. Read `AGENTS.md` — offline review constraints
2. Read `docs/auth-review.md` — review order and expiry cases

## Bootstrap Read Rule
Treat "read HANDOFF.md" as a `/pickup` bootstrap. Read all First Steps before
replying. Give one checked entry and takeaway per file in the first
substantive reply, and identify any missing required files.

## Session Summary

### What Was Done
Prepared the offline auth review and recorded the order in `docs/auth-review.md`.

### Current State
- Producer workspace: auth review folder. Last commit: N/A — no Git checkout.
- Recipient scope: offline review using the two delivered documents.

### What's Next
1. Review the token expiry cases in `docs/auth-review.md` first.

### Failed Approaches
N/A — this session prepared the review and attempted no fixes.

### Open Questions / Blockers
Live Redis availability requires integration access. The offline review can proceed.

### Key Context
Keep producer notes local. The delivered review captures the agreed order.

## Last Exchange (Verbatim)
**Last user prompt:**
> Hand off this auth review. Keep the producer notes local.

**Last assistant response:**
> I’ll pass along the review order and mark integration checks unavailable.

**Load-bearing earlier directives:** N/A — the closing request contains the relevant constraint.

## Reference Files
| File | Purpose |
|------|---------|
| docs/auth-review.md | Review order and expiry cases |

## Verify Inputs
1. `docs/auth-review.md` — source of the agreed review order

## Verify Block
| Claim | Check command | Expected |
|-------|---------------|----------|
| Review document records the agreed first step | `grep -Fx 'Review the token expiry cases first.' docs/auth-review.md` | Exit 0 and `Review the token expiry cases first.` |
| Recipient Git checkout root | — | unverifiable here — recipient received a document folder |
| Recipient branch | — | unverifiable here — no Git checkout |
| Recipient HEAD | — | unverifiable here — no Git checkout |
| Live Redis availability | — | unverifiable here — no integration access |
```

After running the file checker against the receiving folder, report the two
required documents found, the unavailable integration check, and the first
offline review step.

## Common Pitfalls

| Pitfall | Prevention |
|---------|------------|
| Commit includes unrelated index entries | Review the session paths and use a path-scoped commit |
| `--amend` overwrites previous commit | Always create a new commit |
| Pushing without permission | Never push unless user explicitly asks |
| Files present only on the producer's checkout | Validate First Steps and Verify Inputs in the recipient's file set (Step 6) |
| Placeholder text left in template | Check for unfilled `{...}` tokens |
| Appending to old HANDOFF.md | Always overwrite — each handoff is a complete snapshot |
| Handoff without noting uncommitted work | If skipping commit, list uncommitted files in handoff |
| New dated stub (`HANDOFF-<date>.md`) alongside the old one | Write the one canonical `HANDOFF.md`; that sprawl is what confuses the next resume |
| Stale `FORGE-*`/old artifacts left unmarked | Emit a precedence header naming them superseded; recommend cleanup |

## Self-Evolution

Update this skill when:

1. **On missed context**: User reports context not preserved → add to handoff template
2. **On branching failure**: New session didn't find files → improve First Steps section
3. **On workflow friction**: Handoff takes too long → streamline steps
4. **On edge case miss**: Unhandled situation encountered → add to Step 2 table

**Applied Learnings:**

- v3.2.0: Validates recipient-visible read and verification files. Producer
  scratch notes stay out of required reads and checks. Records unavailable
  inputs and ambiguous repo/worktree scope explicitly.
- v3.1.2: **Checkout binding** for parallel-worktree safety. The generated handoff now
  records the absolute checkout/worktree path + branch in Current State, so `/pickup` can
  confirm a handoff belongs to the checkout being resumed and flag a cross-worktree
  mismatch instead of silently resuming from a sibling parallel session's handoff. Pairs
  with pickup 1.2.0's current-checkout-first rule.
- v3.1.1: **Verify-honesty at the point of claim** (after-eval regression). Note-sourced
  results (test counts, build/health) must be labeled `(per session notes — unverified)`
  in prose, not only in the Verify Block — the producer-side form of `/pickup`'s
  anti-fabrication rule. Each Verify Block command must validate its *full* claim
  (`git branch --show-current` for branch names; mark in-dir-unrunnable checks).
- v3.1.0: **Resume-artifact precedence & cleanup** (gap NEW-A/#6 from the A/B eval).
  When competing artifacts coexist (`FORGE-*`, dated stubs, stale `.handoff-fresh/`),
  the generated handoff now emits an `> AUTHORITATIVE — supersedes: …` header naming
  them, writes only the one canonical `HANDOFF.md` (never a new dated stub), and the
  confirmation recommends archiving the dead ones (no auto-delete). Closes the
  divergent-artifact-with-no-precedence-rule failure observed in real logs and the
  fixture eval (P3).
- v3.0.0: Schema v3 — mandatory line-1 `<!-- HANDOFF-SCHEMA -->` marker, a verbatim `## Last Exchange` section (last user prompt + last assistant response + load-bearing directives, captured first in Step 0 so compaction can't strip them), and a machine-runnable `## Verify Block` (claim | check | expected) consumed by the new `/pickup` skill. Added content-completeness assertions and a full-overwrite finalize rule (fixes the 47B-vs-12KB stub inconsistency). Standardizes the verbatim-capture workaround users were forcing manually. **Breaking**: old/hand-written HANDOFF.md files lack the marker — `/pickup` still handles them but flags a weak contract.
- v2.5.0: Added handoff-artifact ignore policy (`--ignore-mode local|shared|off`, default local) so `HANDOFF.md` and `.handoff-fresh/` do not show up as noisy untracked files.
- v2.4.0: Added mandatory bootstrap read rule in HANDOFF.md so "read handoff.md" prompts automatically trigger full First Steps reading before reply.
- v2.2.0: Added explicit manual command contract for `/handoff`; clarified separation of responsibilities between `/handoff` (standard continuity) and `/handoff-fresh` (fork-safe fresh onboarding bundle).
- v2.3.0: Added AGENTS.md-aware behavior for prerequisite checks, instruction-doc parity updates, and HANDOFF validation so Codex/Claude continuity remains aligned.
- v2.1.0: Added Failed Approaches section to template (prevents next session repeating dead ends). Added Quick Mode for lightweight handoffs. Research-backed by cross-referencing Amp, Mother CLAUDE, and willseltzer/claude-handoff approaches.
- v2.0.0: Renamed from handing-off. Fixed frontmatter. Added edge case handling, pitfalls table, git ops table, validation step, concrete example. Extracted templates to templates.md.
- v1.0.0: Initial version based on forging-plans handoff pattern and external best practices

Current version: 3.2.0. See [CHANGELOG.md](CHANGELOG.md) for history.
