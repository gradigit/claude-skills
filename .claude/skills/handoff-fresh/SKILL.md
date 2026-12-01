---
name: handoff-fresh
description: Generates a fork-safe onboarding bundle for a brand-new agent in forked/new-folder repositories. Manual command entry point is /handoff-fresh. Produces structured context/history/status files plus full handoff-everything output in .handoff-fresh/current. Defaults to local git-ignore for handoff artifacts (`HANDOFF.md`, `.handoff-fresh/`) to avoid untracked noise. Do NOT use when only standard HANDOFF.md continuity is needed.
license: MIT
metadata:
  version: "1.11.0"
  author: gradigit
  updated: "2026-12-01"
  tags:
    - handoff
    - onboarding
    - fork-safe
    - continuity
  triggers:
    - "/handoff-fresh"
    - "fresh handoff"
    - "fork-safe handoff"
    - "new-folder handoff"
    - "onboard fresh agent"
---

# Handoff Fresh

Creates a complete, fork-safe onboarding bundle so a brand-new agent can continue work reliably in a forked/new-folder repo.

## Command Contract (Explicit, Manual)

- Primary entry point: `/handoff-fresh`
- Run only when explicitly requested by user
- No implicit hook/side-channel execution
- Output target default: `.handoff-fresh/current` under project root
- Keep `/handoff` separate: `/handoff` = standard continuity, `/handoff-fresh` = fresh-agent onboarding bundle

## Workflow

```
- [ ] 1. Capture the Last Exchange and detect project root and bundle path
- [ ] 2. Apply handoff artifact ignore policy (default local) and plan any archive
- [ ] 3. Run prerequisite sync (unless --no-sync)
- [ ] 4. Collect source context, history, and state
- [ ] 5. Generate canonical bundle handoff.md
- [ ] 6. Generate structured onboarding files
- [ ] 7. Generate handoff-everything.md (full raw path/output)
- [ ] 8. Draft the root HANDOFF.md bridge
- [ ] 9. Validate staged bundle and recipient availability, then publish
- [ ] 10. Confirm handoff-fresh completion
```

## Arguments

- No args: Full generation in `.handoff-fresh/current`
- `--output <dir>`: Select an explicit bundle directory for generation or receipt validation
- `--no-sync`: Skip the `syncing-docs` prerequisite when sync was already handled
- `--archive`: Preserve the previous bundle in `.handoff-fresh/archive/<timestamp>/` after successful publication
- `--dry-run`: Show planned files/sections without writing
- `--ignore-mode <local|shared|off>`: How to ignore handoff artifacts (`HANDOFF.md`, `.handoff-fresh/`)
  - `local` (default): update `.git/info/exclude`
  - `shared`: update `.gitignore`
  - `off`: skip ignore updates
- `--validate-read-gate`: Check a recipient's completed receipt without generating or modifying a bundle
- `--log-token-budget <n>`: Total token budget for session-log continuity payload (default: 12000)
- `--log-digest-max <n>`: Max tokens for `session-log-digest.md` (default: 4000)
- `--log-chunk-max <n>`: Max tokens for `session-log-chunk.md` (default: 8000)

## Validate Read Gate Mode (Agent-Internal Preflight)

This mode is for fresh-agent onboarding flow. End users should not need to run it manually.

Use this mode after the recipient reads the five files and prepares specific takeaways.
For a custom bundle location, pass `--output` or use the script with the selected directory.

```
/handoff-fresh --validate-read-gate
```

Pass the inline receipt on stdin. Use absolute paths for `skill_dir` and `bundle_dir`:

```bash
python3 "$skill_dir/scripts/validate_read_gate.py" --bundle-dir "$bundle_dir" --receipt -
```

Behavior:
- Accepts the inline receipt by default during onboarding. For a saved receipt, pass its path as `--receipt`. Omitting `--receipt` retains validation of legacy bundle `read-receipt.md` files.
- Verifies required checklist entries exist for:
  - `handoff.md`, `claude.md`, `todo.md`, `state.md`, `context.md`
- Verifies each entry is checked (`[x]`) and has a non-empty takeaway
- Returns PASS/FAIL summary

If FAIL:
- Read any outstanding file or resolve access if it is missing. Ask when a required dependency cannot be recovered.
- Complete or repair the receipt with actual takeaways and rerun before Workspace Preparation or coding.
- A PASS verifies receipt completion. Current workspace claims still require the Verify Block.

## Step 1: Capture the Last Exchange and detect project root and bundle path

Snapshot the latest user message, assistant reply, and load-bearing directives before
syncing or searching. Record which material is verbatim, redacted, summarized, or unavailable.

Resolve project root using this priority:
1. `git rev-parse --show-toplevel` (if git)
2. Current directory (`pwd`)

Resolve bundle output path:
- Default: `<project-root>/.handoff-fresh/current`
- If `--output` set: use that path (absolute or project-root relative)

For generation, write the new bundle in a temporary sibling of the final directory
on the same filesystem. Stage the bridge separately beside the root `HANDOFF.md`.
Keep existing outputs in place until Step 9. For a dry run, describe these paths without writing.

## Step 2: Apply ignore policy and plan any archive

If in a git repository, apply ignore policy before generating artifacts:

- `--ignore-mode local` (default): ensure `.git/info/exclude` contains:
  - `HANDOFF.md`
  - `.handoff-fresh/`
- `--ignore-mode shared`: ensure `.gitignore` contains the same entries
- `--ignore-mode off`: skip ignore updates (artifacts may show as untracked)

If `--archive` is set and a previous bundle exists, reserve a new location under
`<project-root>/.handoff-fresh/archive/`. Preserve the previous bundle until the new outputs are published.

## Step 3: Run prerequisite sync

Unless `--no-sync`, run the client-discovered `syncing-docs` skill in full mode. Keep the existing bridge and bundle intact during sync.
If the skill is unavailable or fails, report the outcome and identify any source docs whose currency remains unverified.

Purpose:
- Ensure source docs are current
- Ensure cross-file checks run before bundle snapshot
- Ensure manifest timestamps are up to date

## Step 4: Collect source context, history, and state

Collect from available sources (skip gracefully if missing):

- `CLAUDE.md`, `AGENTS.md` (or equivalent instruction docs)
- `TODO.md`
- `HANDOFF.md`
- `architect/plan.md`, `architect/prompt.md`, other plan docs
- `README.md`, `ARCHITECTURE.md`
- Git state: branch, remotes, last commit, recent commits, status, changed files
- Session status: current phase, blockers, open questions
- Session logs/transcripts (if available): recent turns, decisions, reversals, unresolved debates

If no git repo exists:
- Record `no-git` in `state.md`
- Use filesystem snapshot only

### Recipient availability

Identify the files and tools the recipient will get. The bundle files and files present at the recipient's stated checkout revision or explicitly included in the transfer can support required reads. Resolve their paths from the recipient's project root or selected bundle directory. Use a recipient-relative path and state its base.

Treat producer-only notes, ignored files outside the bundle, transcripts, absolute paths, external links, and local tools as optional provenance unless separately available to the recipient. Carry their allowed decision-bearing context into the relevant bundle file with provenance. Keep missing details and their effect visible. If a missing source prevents the next action, record the blocker and the evidence needed to resolve it. Use observed status and results only.

### Session Log Continuity (token-budgeted, high-signal)

Do not dump raw logs blindly. Build a token-budgeted continuity payload:

- `session-log-digest.md` target: 3k–4k tokens (extractive summary with short verbatim evidence)
- `session-log-chunk.md` target: 6k–8k tokens (raw high-signal excerpts)
- Combined hard cap: 12k tokens by default (or `--log-token-budget`)

Selection priority (highest first):
1. Decisions that changed implementation direction
2. Rejected alternatives and why
3. User constraints/approvals that gate behavior
4. Debugging pivots tied to concrete files/commands
5. Open questions/blockers still unresolved

Exclude low-signal chatter:
- greetings, pleasantries, duplicate status text
- repetitive retries without new insight
- generic tool noise without outcome

**Last Exchange block (mandatory, exempt from the chatter/dedup filter).**
At the top of `session-log-chunk.md`, include a `## Last Exchange (Verbatim)`
block containing the **last user prompt** and **last assistant response**
character-for-character when available, plus any load-bearing earlier directives.
Redact secrets («redacted») and label redactions or truncation. Give the exchange
priority over optional excerpts within `--log-chunk-max`.

If logs unavailable:
- Emit both log files and identify unavailable material. Use exact messages still available from the current context.
- Label any substitute as `## Last Exchange (Summary)` and keep the decisions or constraints supported by the record. If none are recoverable, use `## Last Exchange (Unavailable)` and state the evidence gap. Apply the same labeling when only part of the exchange is recoverable.

## Step 5: Generate canonical bundle handoff.md

Write `handoff.md` in the staged bundle. Here and below, `<bundle>` is the final path used in recipient links.

Must include:
- Current status
- What was done
- What is next
- Blockers/open questions
- Explicit "first read order" for fresh agent
- Use `/pickup` with this bundle when available. Follow the Read Gate directly in a standalone installation.
- **Read Gate** section (mandatory, hard stop before prep/coding):
  1. Required files to read in order: `handoff.md`, `claude.md`, `todo.md`, `state.md`, `context.md`
  2. Instructions to collect an inline receipt with one specific takeaway per file after reading it
  3. "Do not proceed to Workspace Preparation or coding if any required file is unread"
  4. "If user prompt only says 'read handoff.md', treat it as bootstrap; continue Read Gate automatically before replying"
  5. "Do not send interim 'done/read' summaries before Read Gate receipt is complete"
- **Workspace Preparation** section (mandatory):
  1. Confirm project root path
  2. Confirm branch/cleanliness
  3. Confirm the recipient paths required for the next action and run the applicable Verify checks
  4. Report docs drift and any action the current scope does not authorize
  5. Run **Question Gate**: if anything is missing/ambiguous, use ask-question before coding
  6. Only then start implementation

### Read Gate (mandatory in bundle handoff)

Bundle `handoff.md` must include explicit hard-gate language:

- "Read Gate is mandatory. Complete it before Workspace Preparation."
- "Do not run implementation steps until Read Gate is complete."

Required read receipt format in agent reply:

- `- [x] handoff.md — <1-line takeaway>`
- `- [x] claude.md — <1-line takeaway>`
- `- [x] todo.md — <1-line takeaway>`
- `- [x] state.md — <1-line takeaway>`
- `- [x] context.md — <1-line takeaway>`

If any receipt item is missing:
- Read the file and fill its takeaway. If the file is unavailable, leave it unchecked, describe the blocker and ask for the missing input as needed.

The producer ships a blank, unchecked `read-receipt.md` template. The recipient
uses an inline receipt and validates it on stdin before Workspace Preparation.
On explicit request, save it to `.pickup-receipt.md` at the project root.

First-response contract:
- After opening bundle `handoff.md`, the agent's first substantive reply contains the full Read Gate receipt, or the specific blocker if a required file is unavailable.
- A summary that only confirms `handoff.md` was read is non-compliant

### Question Gate (mandatory in bundle handoff)

Workspace Preparation must instruct the fresh agent to use ask-question immediately if blocked or uncertain.

Ask before proceeding when:
- Repo root, branch, or task scope is unclear
- Priority/order conflicts exist across `todo.md` and `state.md`
- Any destructive action is being considered (delete/move/reset/archive)
- Required credentials/config assumptions are missing
- Acceptance criteria are ambiguous

If no answer yet:
- Continue only passive, authorized preparation
- Report assumptions in the response
- Do not begin implementation

## Step 6: Generate structured onboarding files

Generate the following files in the staged bundle:

| File | Required | Purpose |
|------|----------|---------|
| `claude.md` | Yes | Fresh-agent onboarding context (canonical shared core + optional Claude appendix) |
| `agents.md` | Yes | Fresh-agent onboarding context mirror for non-CLAUDE agents (same shared core as `claude.md` + optional agent appendix) |
| `todo.md` | Yes | Task list and execution status |
| `handoff.md` | Yes | Canonical bundle handoff snapshot |
| `context.md` | Yes | Project/domain context, architecture snapshot, decision log summary |
| `reports.md` | Yes | Validation/test/report summary |
| `artifacts.md` | Yes | Artifact inventory and pointers |
| `state.md` | Yes | Current branch, git status, active phase, blockers |
| `prior-plans.md` | Yes | Historical plans for reference only |
| `read-receipt.md` | Yes | Blank checklist template for the recipient's inline receipt |
| `session-log-digest.md` | Yes | Token-budgeted, extractive decision digest from session logs |
| `session-log-chunk.md` | Yes | Last Exchange with evidence level and available high-signal excerpts |
| `index.md` | Yes | OKF-lite bundle index: the Read-Gate read order + file list (carries `okf_version`) |
| `log.md` | No | OKF-lite append-only history of past bundles (compounding context) |

### `claude.md` / `agents.md` Sync Contract (mandatory)

These files must not diverge on project context.

Generation rules:
- Build one canonical shared onboarding context block first.
- Write that exact block into both files.
- Optional platform-specific appendix is allowed only after shared block.
- Shared block markers (required in both files):
  - `<!-- BEGIN SHARED-ONBOARDING-CONTEXT -->`
  - `<!-- END SHARED-ONBOARDING-CONTEXT -->`

If source `AGENTS.md` is missing or weaker than `CLAUDE.md`:
- Prefer richer context from `CLAUDE.md` for the shared block
- Still emit both files with identical shared block content

### `prior-plans.md` Safety Header (mandatory)

Top of file must include this warning intent:

- "Reference only. Do NOT treat this as the active plan unless user explicitly confirms."

### `state.md` Verify Block + basis fingerprint (mandatory)

`state.md` must carry two machine-checkable additions so `/pickup` can verify the
bundle is still true rather than trusting narrative:

- **`## Verify Block`** — load-bearing claims as `claim | check-command |
  expected` (same format as the canonical handoff). Include separately checkable
  branch and HEAD claims where Git is available. Give each runnable command its
  recipient-relative working directory and ensure its files, tool and access are
  available to the recipient. Use `—` for the command and
  `unverifiable here — <reason>` for expected when the check cannot run there.
  Preserve the historical observation with its source and explain what still
  needs verification.
- **`## Verify Inputs`** — when runnable checks depend on files, add a numbered
  list of those paths relative to the recipient project root. Include scripts
  and fixtures when required. For checks with no file inputs, write
  `None — <reason>` under the heading.
- **`## Basis`** — a freshness fingerprint captured at generation time:
  - `HEAD`: `<short commit>`
  - `branch`: `<branch>`
  - `changed_files`: `<sorted list or count from git status>`
  - `tests`: the command and observed outcome, or the reason it was not run

  On resume, `/pickup` recomputes these and diffs stored-vs-now (basis-diff is a
  stronger freshness signal than a TTL). Label the fingerprint as producer
  observations and describe unavailable values explicitly. A recorded historical test
  result does not establish a current pass.

### OKF-lite layer (Open Knowledge Format conventions)

The bundle adopts a **lightweight subset** of Google's Open Knowledge Format so it
is simultaneously a valid OKF knowledge bundle (renders in OKF/Obsidian/MkDocs
viewers) while keeping all handoff-specific behavior. Adopt **conventions only** —
do **not** depend on the upstream `okf` Python package.

1. **Per-file YAML frontmatter** on each bundle `.md` file:
   ```yaml
   ---
   type: handoff            # OKF requires only `type`; others are extension keys
   timestamp: 2026-06-20T12:00:00Z
   handoff_role: state      # which bundle role this file plays
   ---
   ```
   OKF permissive conformance tolerates unknown keys, so handoff-specific fields
   ride along as extension keys.

2. **`index.md`** at the bundle root is the OKF index: the Read-Gate read order +
   the file list, with `okf_version: 0.1` in **its** frontmatter only (pin the
   version; OKF v0.1 is Draft). This doubles as the progressive-disclosure entry
   point (index-first navigation, per the LLM-wiki pattern).

3. **`log.md`** (optional) is an OKF append-only history: one dated line per past
   bundle generation, so context compounds across handoffs without breaking the
   "current snapshot is complete" invariant (the snapshot files are still
   overwritten each run; only `log.md` appends).

Emit/validate the frontmatter and `index.md` with the local pyyaml-only helper
`scripts/okf_bundle.py` (no BigQuery/ADK/Gemini/pydantic dependency, and no
4-required-key strict validation — the OKF spec requires only `type`).

## Step 7: Generate handoff-everything.md

Write `handoff-everything.md` in the staged bundle.

This is the full "everything" path/output and must include:
- Full file list in bundle
- Source files consumed
- Git history excerpt (or no-git note)
- Raw status snapshot
- Timestamp and generation command
- Session-log continuity budget summary (targets, actual estimates, exclusions)

Also add pointer in `artifacts.md`:
- Bundle-relative path to `handoff-everything.md`. Label sanitized producer-only source paths as historical provenance.

## Step 8: Draft the root HANDOFF.md bridge

Write a short draft for `<project-root>/HANDOFF.md` beside the existing entry point:

- A fresh bundle was generated
- Canonical fresh read path is `<bundle>/handoff.md`, relative to project root when the bundle is under it. If an explicit `--output` is outside the root, give the local path and state which bundle directory and bridge target must be transferred or updated for the recipient.
- If prompt says "read HANDOFF.md", use `/pickup` with the selected entry when available. For standalone use, open the bundle handoff and follow its Read Gate directly.
- Complete bundle Read Gate fully before replying
- No interim one-file summary is allowed
- Validate the inline Read Gate receipt on stdin before Workspace Preparation. Save it only if requested.
- If prep is blocked or ambiguous, use ask-question before coding

Keep this bridge short and non-destructive.

## Step 9: Validate staged bundle and recipient availability, then publish

Before confirmation, verify:

- [ ] Walk the draft bridge and all five mandatory reads in the intended layout. Resolve final package paths exclusively against staged files and check other dependencies in the recipient checkout or confirmed transfer list.
- [ ] Inspect Verify commands and invoked scripts before running them. Execute only passive checks already authorized in the available environment. Label unavailable or unauthorized checks `unverifiable here — <reason>` and report blocked actions without executing them.
- [ ] All required bundle files exist. Label unavailable optional material and give a source for essential decision summaries.
- [ ] `prior-plans.md` contains reference-only warning
- [ ] `handoff-everything.md` exists and is referenced in `artifacts.md`
- [ ] `state.md` includes current status (or explicit no-git status)
- [ ] `context.md` includes project context/history summary
- [ ] Draft root bridge points to the final bundle handoff path
- [ ] Draft root bridge includes the bootstrap rule for "read HANDOFF.md" prompts
- [ ] `read-receipt.md` lists all five required files with unchecked boxes and blank takeaways
- [ ] Bundle `handoff.md` explains `/pickup` and the standalone inline receipt validator before Workspace Preparation
- [ ] `claude.md` and `agents.md` both contain SHARED-ONBOARDING-CONTEXT marker block
- [ ] Shared block content in `claude.md` and `agents.md` is byte-identical
- [ ] Both session-log files exist and `session-log-chunk.md` labels the exchange as verbatim, summary, or unavailable.
- [ ] `state.md` contains a `## Verify Block` (`claim | check-command | expected`) and a `## Basis` fingerprint (HEAD, branch, changed_files, tests)
- [ ] `index.md` exists with `okf_version` and the Read-Gate read order; each bundle `.md` carries OKF frontmatter (`type` + `timestamp`)
- [ ] Combined session-log payload is within configured token budget
- [ ] If in git repo and `--ignore-mode` is not `off`, selected ignore file contains `HANDOFF.md` and `.handoff-fresh/`

Report unresolved mandatory paths by name. Keep the existing entry point and bundle active if staging or validation fails.

Use the sibling `handoff` file checker with its stage projection, or map the same
paths manually in a standalone installation. See the [preflight example](templates.md#recipient-preflight-example).
While staging, an earlier bundle and bridge provide no evidence that a new package file exists.

After preflight, keep a recovery copy of the previous bridge and move the previous
bundle to a unique recovery sibling. Rename the staged bundle into place and atomically
replace the bridge last. Before confirming, open the published bridge and rerun the
checks from the actual checkout with final paths. Treat remote transfer as unverified
until the files can be checked there. On failure, move the new files back to staging
and restore the prior bridge and bundle, including paths that previously were absent.
On interruption, restore prior output before retry if publication cannot be verified.
Move the recovery bundle to the `--archive` location only after final validation passes.

## Step 10: Confirm completion

Output:

- Bundle output path used
- Files generated
- Root bridge status (`HANDOFF.md` updated or created)
- Ignore policy result (`local` / `shared` / `off`, and target file updated if applicable)
- Recipient availability result and any unavailable verification or action blockers. For a transfer using the default ignore mode, include the root bridge and full bundle explicitly.
- Any recovery or archive path left on disk
- Next prompt with the actual published recipient path: “Read `<recipient-bundle-path>/handoff.md` and continue.” For local external output, show the actual local path and what is needed to transfer it.

## Fork / New-Folder Reliability Rules

- Record the checkout and source provenance needed to interpret historical evidence.
- Use recipient-relative dependencies and label producer-only provenance.
- Keep bundle deterministic: overwrite `current/` each run (no append)

## Example

**Input:**
```
/handoff-fresh
```

**Output files (`.handoff-fresh/current/`):**
- claude.md
- agents.md
- todo.md
- handoff.md
- context.md
- reports.md
- artifacts.md
- state.md
- prior-plans.md
- read-receipt.md
- session-log-digest.md
- session-log-chunk.md
- handoff-everything.md
- index.md (OKF bundle index, carries okf_version)
- log.md (optional OKF append-only history)

Plus bridge file:
- `HANDOFF.md` (root pointer to bundle handoff, line-1 schema marker `producer=handoff-fresh-bridge`)

## Self-Evolution

Update this skill when:
1. Required onboarding files change
2. Fork/new-folder failure mode is discovered
3. `handoff-everything.md` is missing context needed by fresh agents
4. Users report ambiguity between `/handoff` and `/handoff-fresh`

**Applied Learnings:**
- v1.11.0: Checks the bridge, mandatory reads and Verify inputs against the recipient's file set, keeps optional provenance separate and leaves the read receipt for the recipient to complete.
- v1.10.0: Added a verbatim `## Last Exchange` block in `session-log-chunk.md` (exempt from the chatter filter), a `## Verify Block` + `## Basis` fingerprint in `state.md` (consumed by `/pickup` for verify-still-true), and an OKF-lite layer (per-file `type`+`timestamp` frontmatter, root `index.md` with `okf_version: 0.1`, optional append-only `log.md`) via the local pyyaml-only `scripts/okf_bundle.py` — no dependency on the upstream OKF package. The read-gate validator is now generalized (`--required-list`, `--required-from-firststeps`) and shared with `/pickup`.
- v1.9.0: Added explicit handoff-artifact ignore policy (`--ignore-mode local|shared|off`, default local) so fresh-bundle outputs and bridge `HANDOFF.md` do not pollute git status by default.
- v1.8.0: Strengthened root HANDOFF bridge wording so "read HANDOFF.md" is treated as bootstrap and forces immediate switch to bundle Read Gate before reply.
- v1.7.0: Added token-budgeted session-log continuity artifacts (`session-log-digest.md` + `session-log-chunk.md`) with high-signal selection rules to improve continuity without flooding context windows.
- v1.6.0: Added mandatory `claude.md`/`agents.md` shared-context parity contract using SHARED-ONBOARDING-CONTEXT marker blocks and byte-identical validation.
- v1.5.0: Added bootstrap/autostart Read Gate rule for single-file `handoff.md` prompts and a first-response contract that forbids interim one-file summaries.
- v1.4.2: Clarified that `--validate-read-gate` is agent-internal preflight enforcement, not a required manual user step.
- v1.4.1: Added executable validator script (`scripts/validate_read_gate.py`) for deterministic pass/fail Read Gate preflight enforcement.
- v1.4.0: Added explicit `/handoff-fresh --validate-read-gate` preflight mode that enforces checked read receipts with non-empty takeaways before coding.
- v1.3.0: Added mandatory Read Gate hard-stop rules, required read receipt checklist with per-file takeaways, and required `read-receipt.md` artifact to prevent agents from skipping required context files.
- v1.2.0: Added mandatory Question Gate guidance in bundle handoff so fresh agents ask clarifying questions during workspace prep before coding.
- v1.1.0: Switched default output to `.handoff-fresh/current/`, added optional archive flow, added mandatory Workspace Preparation section, and added root `HANDOFF.md` bridge pointer to fresh bundle handoff.
- v1.0.0: Initial fork-safe fresh-agent bundle workflow with explicit manual command contract and hybrid output model.

Current version: 1.11.0. See [CHANGELOG.md](CHANGELOG.md) for history.
