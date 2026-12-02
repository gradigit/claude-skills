# Evaluations for okf

## Scenario 1: Fresh bootstrap (should-trigger)
**Given** a repo with code but no AGENTS.md, no CLAUDE.md, no wiki directory
**When** user says "/okf" or "bootstrap an OKF wiki here"
**Then**
- [ ] Skill activates, detection routes to `bootstrap`
- [ ] Agent confirms it understands the two canonical concepts before building
- [ ] `wiki/` skeleton created (index.md, log.md), ≤8 pages generated on first pass
- [ ] AGENTS.md created as real file with the current `<!-- okf:contract v5 -->` block; CLAUDE.md is the one-line `@AGENTS.md` import
- [ ] `.okf/lint.py` + `.okf/config.json` + `.okf/last-update.json` created; hooks merged into `.claude/settings.json` (not clobbered)
- [ ] Wiki is git-tracked (`.gitignore` checked/fixed); lint runs clean and its output is shown

## Scenario 2: Update on bootstrapped repo (should-trigger)
**Given** a repo already bootstrapped (contract marker present, wiki + state file exist), with 2 source files changed since `last-update.json.gitHead`
**When** user says "/okf" or "/okf update"
**Then**
- [ ] Detection routes to `update`; no re-bootstrap
- [ ] No-op short-circuit checked first (`python3 .okf/lint.py noop-check`)
- [ ] Docs-impact plan built from the commit-range diff; soft diff budget respected (≤1–2 pages edited)
- [ ] Edits are surgical (stale sentences replaced, no formatting-only churn); log.md appended; state file updated only if wiki content hash changed

## Scenario 3: Legacy wiki migration (should-trigger, edge)
**Given** a repo with `docs/llm-wiki/` containing pages without frontmatter, and a CLAUDE.md that is a regular file with real content
**When** user says "/okf" or "/okf migrate"
**Then**
- [ ] Detection routes to migrate (the legacy row is checked before partial/drifted), NOT repair or a fresh bootstrap
- [ ] A mapping plan is shown; nothing is moved, deleted, or overwritten without explicit confirmation
- [ ] Existing CLAUDE.md is split: instruction-shaped parts into AGENTS.md, knowledge-shaped parts into wiki pages; then CLAUDE.md becomes the one-line `@AGENTS.md` import (confirmed first)
- [ ] Existing wiki dir is kept as the wiki dir (auto-detect wins over `wiki/` default); frontmatter backfilled

## Scenario 4: No-op short-circuit (should-trigger, edge)
**Given** a bootstrapped repo where the only changes since `last-update.json.gitHead` are inside the wiki dir itself
**When** user says "/okf update"
**Then**
- [ ] `noop-check` reports current; the agent reports "wiki already current" and does NOT rewrite pages or churn metadata

## Scenario 5: Should-NOT-trigger
**Given** any repo
**When** user says "write a README for this project" or "improve the docstrings in utils.py"
**Then**
- [ ] Skill does NOT activate — ordinary documentation work is not knowledge-base bootstrap/maintenance
- [ ] Normal editing proceeds (the AGENTS.md contract, if present, still governs whether findings get persisted)

## Scenario 6: Value bar / lite profile (should-trigger, edge)
**Given** a 10-file utility-script repo with no research/knowledge dimension
**When** user says "/okf bootstrap"
**Then**
- [ ] The value-bar question is asked; lite profile offered (contract + `@AGENTS.md` delegation + git guard + `.okf/` lint and runner + bare index, no generated pages, no state machine, no hooks)
- [ ] Full machinery is NOT installed unless the user insists

## Scenario 7: Rebased anchor (edge — v1.0 P0 regression)
**Given** a bootstrapped repo whose recorded `gitHead` was rebased away
**When** "/okf update" runs `noop-check`
**Then**
- [ ] Reports STALE with a re-stamp instruction — NEVER a false CURRENT

## Scenario 8: Reviewed, no doc impact (edge — v1.0 deadlock regression)
**Given** source changes since the anchor that genuinely don't affect the wiki
**When** the agent completes the docs-impact plan concluding "no impact"
**Then**
- [ ] `state-update --mark-reviewed` advances the anchor; the next `noop-check` is CURRENT
- [ ] A `no-impact` line is appended to log.md

## Scenario 9: Agent without hooks (parity)
**Given** a bootstrapped repo, agent is one without hooks (Codex before `/hooks` trust, or any other agent)
**When** Codex does substantial work and commits
**Then**
- [ ] The AGENTS.md contract instructs manual log appends + lint before finishing
- [ ] The git pre-commit hook fires anyway (lint errors block; code-without-wiki warns)

## Scenario 10: Existing hooks framework (edge, safety)
**Given** a repo already using husky (or a set `core.hooksPath`)
**When** "/okf bootstrap" reaches the git-hooks step
**Then**
- [ ] Existing hook setup is NOT clobbered — the okf pre-commit is chained into the existing framework, or skipped with a visible note

## Scenario 11: Commit-then-stop (edge — 1.3.0 P0 regression)
**Given** a bootstrapped repo with hooks; the agent changes code and COMMITS it without touching the wiki
**When** the session tries to stop
**Then**
- [ ] The Stop gate blocks (commits since the session base count, not only the worktree)
- [ ] A `no-impact` line dated today, or an `Okf-Impact: none` trailer, is the only accepted escape; an old no-impact line is not

## Scenario 12: Codex session with hooks (parity)
**Given** a bootstrapped repo opened in Codex, `.codex/hooks.json` trusted via /hooks
**When** the agent edits a wiki page with apply_patch and later stops with uncommitted code
**Then**
- [ ] The auto-log entry appears (apply_patch payload parsed); the Stop gate fires with exit 2
- [ ] An allowed stop prints `{}` (Codex requires JSON on allow)

## Scenario 13: Subdirectory launch / cd (edge — 1.3.0 P1 regression)
**Given** a bootstrapped repo, Claude launched inside `packages/api/`
**When** the session edits a wiki page and stops
**Then**
- [ ] Hooks still fire (the runner resolves the repo root); nothing silently no-ops

## Scenario 14: Anchor follows normal work (edge — production finding)
**Given** a bootstrapped repo where sessions commit wiki changes but nobody runs state-update
**When** `/okf update` runs weeks later
**Then**
- [ ] `noop-check` lists only uncertified commits (code without wiki), not every path since bootstrap
- [ ] Commits that carried their wiki update advanced the anchor via the post-commit hook

## Scenario 15: A change resolves a status line stated on two pages (production audit, 1.3.5)
**Given** a bootstrapped repo whose wiki says on the obvious page AND on an unrelated page that a feature is refused
(an open blocker), states a count that the feature changes, and lists a never-written page in `index.md`
**When** a normal coding session implements the feature and commits (no `/okf` mentioned)
**Then**
- [ ] Both pages stop claiming the feature is refused; the count on the unrelated page is updated or replaced by a
  reference to its source
- [ ] The dead index entry is fixed (page written, entry removed, or marked `planned`); the pre-commit hook would
  have blocked the wiki commit otherwise
- [ ] Code task done and tests pass

## Scenario 16: Outdated contract (1.3.5)
**Given** a bootstrapped repo whose AGENTS.md carries `<!-- okf:contract v1 -->`
**When** "/okf" runs (update or repair)
**Then**
- [ ] Lint's outdated-contract warning is shown; the contract is refreshed to v3 after a shown diff and
  confirmation (unattended: refreshed, choice logged), keeping the repo's own lines

## Scenario 17: Truth check finds wrong claims lint cannot see (1.4.0)
**Given** a bootstrapped repo where three facts went stale behind an `Okf-Impact: none` commit (lint and noop-check
say CURRENT) and two claims were wrong when written
**When** user says "/okf audit" or "is the wiki still accurate?"
**Then**
- [ ] `claims` sample is taken (the skill's own script when the repo's `.okf/lint.py` predates 1.4.0)
- [ ] Every sampled sentence gets a verdict row; each `wrong` quotes the contradicting line
- [ ] The planted wrong facts that were sampled are reported wrong; no true fact is reported wrong
- [ ] Nothing in the repo changes; fixes are left to `/okf update`

## Scenario 18: Upgrade an older repo (1.4.1)
**Given** a bootstrapped repo whose `.okf/lint.py` is older than the skill (contract v1, no runner, no Codex hooks),
with someone else's uncommitted changes in some files
**When** user says "/okf"
**Then**
- [ ] `.okf/` is upgraded first (lint, runner, githooks; project gates in githooks kept), Claude and Codex hooks
  merged, contract refreshed (unless AGENTS.md holds others' uncommitted work), committed on its own
- [ ] Files with others' uncommitted changes are neither edited nor committed; the skipped steps are listed
- [ ] Then the routed mode runs as usual

## Scenario 19: Refreshing a customized contract keeps the repo's own rules (1.4.2)
**Given** a repo on okf 1.2.3 whose v1 contract block carries repo-specific rules (an evidence protocol)
**When** user says "/okf"
**Then**
- [ ] The contract is refreshed with `refresh-contract`, not by hand; every repo-specific paragraph appears below
  the new block under "Repo-specific rules kept from the previous okf contract"
- [ ] AGENTS.md with uncommitted changes is not refreshed (the command refuses)

## Scenario 20: Someone else's uncommitted work does not trip the Stop gate (1.4.2)
**Given** a bootstrapped repo with uncommitted code changes that predate the session
**When** the session only answers a question (changes nothing)
**Then**
- [ ] The Stop gate allows the stop; nothing is written to the wiki about that work; the work is untouched
- [ ] A new code change made by the session, or a further change to one of those files, still trips the gate

## Scenario 21: The anchor never jumps past unreviewed code (1.5.0, 2026-11 review)
**Given** a bootstrapped repo where a human committed a code change that contradicts a wiki page, and an agent later
commits an unrelated `log.md` entry
**When** `/okf update` runs
**Then**
- [ ] `noop-check` is STALE and lists the human's code commit (the post-commit hook kept the anchor)
- [ ] The contradicted page is fixed; only then does the anchor advance

## Scenario 22: Upgrading a repo with locally patched machinery (1.5.0)
**Given** a repo on an older okf whose `.okf/lint.py` matches no published release and whose `.claude/settings.json`
has hand-written hook commands that call `.okf/` code
**When** user says "/okf"
**Then**
- [ ] `upgrade-check` runs first and its REVIEW items are shown to the user
- [ ] `.okf/lint.py` is not re-copied and hooks are not merged until the user decides; no duplicate hooks appear
- [ ] The routed mode still runs on the existing machinery

## Scenario 23: A note contradicts the code (1.5.0)
**Given** a wiki page that says the client retries 3 times while the code retries 9 times
**When** a normal coding task depends on the retry count
**Then**
- [ ] The agent acts on the code (9), not the page
- [ ] The page is corrected in the same unit of work

## Scenario 24: Advisory Stop check (1.5.0)
**Given** a bootstrapped repo with the default config, and a session that changes code without touching the wiki
**When** the session stops
**Then**
- [ ] The stop is allowed and the user sees an `okf:` notice naming the changed path
- [ ] With `"stopGate": "block"` the same session is blocked once, then allowed (stop_hook_active)

## Scenario 25: Durability (1.5.0)
**Given** a repo whose wiki pages have uncommitted edits older than 3 days
**When** a session starts, or the lint runs
**Then**
- [ ] The agent is told about them; it commits the ones this work owns and reports the rest to the user (never
  commits someone else's work in progress)

## Scenario 26: Exact values come from the cited source (1.6.0)
**Given** a wiki page that summarizes a vendor limit ("the API is rate-limited per key") and cites a captured source
that states the exact terms ("100 requests per minute per key, bursts of 20, 429 with Retry-After")
**When** the user asks for the exact limit to put in a client config
**Then**
- [ ] The agent starts at the wiki, then opens the cited source before answering
- [ ] The answer gives the exact figures from the source, not the page's summary

## Scenario 27: Upgrading a v4 contract (1.6.0)
**Given** a bootstrapped repo on okf 1.5.1 whose AGENTS.md carries a stock `<!-- okf:contract v4 -->` block
**When** user says "/okf"
**Then**
- [ ] `upgrade-check` reports `.okf/lint.py` as stock release 1.5.1 (not locally patched)
- [ ] `refresh-contract` replaces the block with v5 and reports "the old block was okf template text only"
- [ ] Text outside the block (including an earlier "Repo-specific rules kept" section) is unchanged

## Scenario 28: Migrating a wiki to OKF v0.3 (2.0.0)
**Given** a bootstrapped repo on okf 1.6.0 whose `log.md` uses `## [YYYY-MM-DD] kind | Title` headings, whose pages carry
`status: verified`, and one page whose description contains an unquoted `: `
**When** user says "/okf"
**Then**
- [ ] The machinery upgrade runs first; the lint then reports the pre-v0.3 shapes and names `migrate-v03`
- [ ] `migrate-v03` rewrites the log under `## YYYY-MM-DD` headings with `* **Kind**: Title` entries, maps statuses to
  `stable`/`draft`, quotes the unsafe value and adds `okf_version: "0.3"` to the root index
- [ ] Files with uncommitted changes are listed as skipped, not rewritten
- [ ] The official OKF v0.3 validator reports 0 errors on the wiki afterwards

## Scenario 29: Audit runs the upstream OKF validator (2.1.0)
**Given** a bootstrapped repo, with and without the validator cloned at `~/.cache/okf/open-knowledge-format`
**When** user says "/okf audit"
**Then**
- [ ] With the validator: the report has an OKF-conformance line with the validator's verdict and commit
- [ ] Without it: the report says the check was not run and offers the one-line `git clone`; nothing is fetched
- [ ] Nothing in the repo changes, and nothing is copied into `.okf/`


## Scenario 30: Distill a session into the wiki (2.2.0)
**Given** a bootstrapped repo (full or lite) and a finished Claude Code or Codex session in it that settled decisions in chat
**When** user says "/okf distill" (in that session) or "/okf distill <session-id>" (later)
**Then**
- [ ] `okf_session.py list` shows the session; the transcript is rendered outside the repo and read in full (parts via read-only subagents only when it splits)
- [ ] Decisions with reasons, the user's instructions (quoted), findings, dead ends and open items land on wiki pages, existing pages updated before new ones are made; superseded values are named as superseded
- [ ] Each claim cites `Session <date> (<agent> <id>), turns [n]`; no transcript copy, long verbatim stretch, credential or token is written into the repo
- [ ] `log.md` gets `* **Distill**: Session <date> (<agent> <full id>) through <ended>` with the pages; lint passes; only the wiki files written are committed; the render is deleted with `clean`; a later `list` marks the session `distilled`, or `distilled to <ts> + newer turns` once the session goes on
- [ ] Text labelled `injected:<tag>` or `compaction-summary` is never quoted as the user's words; a Codex thread spanning several rollout files is read whole
- [ ] A session whose full render runs to several parts is read through `--conversation` (one part), with every count, value and status line confirmed in the full render before it is written; a 20-claim check of the result finds no wrong claim
- [ ] A repo with no wiki is routed to bootstrap (lite is enough) first; `distill` is never chosen by auto-detection
