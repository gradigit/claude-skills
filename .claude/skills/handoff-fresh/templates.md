# handoff-fresh templates

## prior-plans.md header

```markdown
# Prior Plans (Reference Only)

⚠️ Reference only. Do NOT treat this as the active plan unless the user explicitly confirms it.
```

## handoff.md workspace preparation block

```markdown
## Read Gate (Mandatory — complete before prep/coding)
Use `/pickup` with this bundle when available. Otherwise follow this Read Gate directly.

Read these files in order:
1. `handoff.md`
2. `claude.md`
3. `todo.md`
4. `state.md`
5. `context.md`

After reading each file, check its entry and record a specific takeaway in an inline
receipt. Include the complete receipt in the first substantive reply:
- [x] handoff.md — <1-line takeaway>
- [x] claude.md — <1-line takeaway>
- [x] todo.md — <1-line takeaway>
- [x] state.md — <1-line takeaway>
- [x] context.md — <1-line takeaway>

If any required file is unread or takeaway is missing:
- Read it before proceeding. If it is unavailable, leave the entry unchecked and report the specific blocker. Ask for the missing input as needed.

Bootstrap/autostart rule:
- If the user asks only to read this `handoff.md`, treat it as onboarding bootstrap.
- Continue to read all required Read Gate files before replying.
- Do not send interim "done, I read handoff.md" summaries.

Preflight before coding:
- Pass the inline receipt to the validator script with `--bundle-dir` set to this bundle and `--receipt -`.
- On explicit request, save the receipt to `.pickup-receipt.md` at the project root.
- Resolve failed entries using actual reads and rerun before Workspace Preparation.

## Workspace Preparation (Do before coding)
1. Confirm repo root and current branch.
2. Confirm working tree status and note uncommitted changes.
3. Confirm required paths in this checkout. Inspect each Verify command and its scripts before running passive, authorized checks from `state.md`.
4. Report drift and blocked checks or actions. Keep destructive, external or otherwise unauthorized actions pending.
5. Run Question Gate:
   - If required information is missing/ambiguous, use ask-question before coding.
   - If no answer yet, continue only passive, authorized preparation and report assumptions in the response.
6. Start implementation only after steps 1-5 are complete.
```

## read-receipt.md template

```markdown
# Read Receipt (Mandatory Before Prep/Coding)

This bundle ships a blank template. Prepare an inline receipt from actual reads.
On explicit request, save the completed receipt to `.pickup-receipt.md` at the project root.

- [ ] handoff.md — 
- [ ] claude.md — 
- [ ] todo.md — 
- [ ] state.md — 
- [ ] context.md — 

Pass receipt validation before Workspace Preparation or coding.
```

## session-log-digest.md template

```markdown
# Session Log Digest (Token-Budgeted)

Token target: 3000-4000
Scope: Extractive, high-signal decisions with brief verbatim evidence.

## Decision Timeline
- [time/phase] Decision: ...
  - Why: ...
  - Evidence snippet: "..."

## Rejected Alternatives
- Option: ...
  - Rejected because: ...

## User Constraints and Approvals
- Constraint/approval: ...

## Open Questions
- ...
```

## session-log-chunk.md template

```markdown
# Session Log Chunk (High-Signal Raw Excerpts)

Token target: 6000-8000
Rule: Include only high-signal excerpts (decisions, pivots, blockers). Exclude low-signal chatter.

## Last Exchange (Verbatim)
<!-- Preserve the exact exchange when available. Redact secrets («redacted») and label redactions. Use Last Exchange (Summary) for supported summaries or Last Exchange (Unavailable) to state the evidence gap. -->
**Last user prompt:**
> {verbatim last user message}

**Last assistant response:**
> {verbatim last assistant message with any truncation labeled}

**Load-bearing earlier directives (verbatim, in order):**
1. "{quoted directive}"

## Excerpt 1
[context note]
> raw excerpt ...

## Excerpt 2
[context note]
> raw excerpt ...
```

## index.md template (OKF bundle index)

```markdown
---
type: index
okf_version: 0.1
timestamp: {ISO-8601}
handoff_role: index
---
# Bundle Index

Read in this order (Read Gate):
1. handoff.md
2. claude.md
3. todo.md
4. state.md
5. context.md

Other files: agents.md, reports.md, artifacts.md, prior-plans.md, read-receipt.md,
session-log-digest.md, session-log-chunk.md, handoff-everything.md, log.md
```

## log.md template (OKF append-only history, optional)

```markdown
---
type: log
timestamp: {ISO-8601}
handoff_role: log
---
# Bundle History (append-only)

- {ISO-8601} — bundle regenerated at HEAD {short-commit}, branch {branch}
```

## per-file OKF frontmatter (prepended to each bundle .md via scripts/okf_bundle.py)

```yaml
---
type: handoff
timestamp: {ISO-8601}
handoff_role: {state|context|todo|...}
---
```

## shared onboarding context block template (must be identical in claude.md and agents.md)

```markdown
<!-- BEGIN SHARED-ONBOARDING-CONTEXT -->
# Shared Onboarding Context

## Project Snapshot
...

## Build/Test Commands
...

## Key Files and Rules
...
<!-- END SHARED-ONBOARDING-CONTEXT -->
```

## preflight validator pass/fail output

```markdown
## Read Gate Preflight
Status: PASS
- [x] handoff.md takeaway present
- [x] claude.md takeaway present
- [x] todo.md takeaway present
- [x] state.md takeaway present
- [x] context.md takeaway present

Ready to begin Workspace Preparation.
```

## root HANDOFF.md bridge note

Use the final bundle's path when it differs from the default shown here.

```markdown
<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff-fresh-bridge -->
# Context Handoff Bridge

A fresh-agent bundle was generated.

Read this first instead:
- `.handoff-fresh/current/handoff.md`

If prompted to read `HANDOFF.md`, use `/pickup` with this entry point when available. In a standalone install, open `.handoff-fresh/current/handoff.md` and follow its Read Gate.

Complete the full Read Gate before a substantive reply. Validate the inline receipt before Workspace Preparation. Save it only on request.

If workspace prep is blocked or ambiguous, use ask-question before coding.
```

## artifacts.md pointer block

```markdown
## Everything Path
- Bundle-relative: `handoff-everything.md`

## Session Log Continuity
- Bundle-relative: `session-log-digest.md`
- Bundle-relative: `session-log-chunk.md`
- Token budget: `{configured_budget}` / Actual estimate: `{actual_estimate}`
```

## completion summary ignore-policy line

```markdown
## Ignore Policy
- Mode: `{local|shared|off}`
- Target file: `{.git/info/exclude|.gitignore|none}`
- Entries: `HANDOFF.md`, `.handoff-fresh/`
```

## Recipient preflight example

`state.md` names file dependencies of runnable Verify checks from the recipient root:

```markdown
## Verify Inputs
1. `scripts/smoke.py`
2. `tests/fixtures/smoke.json`
```

Use `None — Git checks need no supporting files` under `## Verify Inputs` for Git-only checks. Resolve `handoff_skill_dir`, `staged_bundle`, `staged_bridge`, and `recipient_root` to absolute paths. `bundle_relative` is the final bundle path under the recipient root. Include the bridge and all five mandatory reads:

```bash
python3 "$handoff_skill_dir/scripts/check_recipient_files.py" \
  --artifact "$staged_bundle/state.md" --recipient-root "$recipient_root" \
  --staged-bundle "$staged_bundle" --bundle-path "$bundle_relative" \
  --staged-bridge "$staged_bridge" \
  --require HANDOFF.md --require "$bundle_relative/handoff.md" \
  --require "$bundle_relative/claude.md" --require "$bundle_relative/todo.md" \
  --require "$bundle_relative/state.md" --require "$bundle_relative/context.md"
```

This projects the draft bridge and staged bundle into the intended final layout. It checks other files directly in the recipient checkout. Read the draft bridge to confirm it names the intended final handoff path.

If the recipient checkout is unavailable, build a manifest of confirmed non-package files and final package paths mapped from files you opened in the staged bundle and draft bridge. Exclude active or previous package paths from the manifest's input. Use `--recipient-manifest "$recipient_manifest"` in place of `--recipient-root` and omit the three projection flags. Report the result as manifest membership only.

After publication, read the actual bridge and rerun the check with the actual `--recipient-root`, `--artifact "$recipient_root/$bundle_relative/state.md"` and the same required paths, without projection flags. Keep recovery copies until this check passes. If the recipient is separate, repeat validation where the transfer lands before confirming receipt. For explicitly external local output, perform the staged and final checks directly against the selected directory and report transfer status separately.
