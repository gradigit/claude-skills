# Handoff Templates

- [Canonical HANDOFF.md](#canonical-handoffmd)
- [Confirmation](#confirmation)
- [Quick and emergency variants](#quick-and-emergency-variants)

## Canonical HANDOFF.md

Use the schema marker exactly on line 1. Add a precedence header below it
only for stale artifacts covering this scope. In First Steps, remove example
entries that the recipient will not receive. Use the handoff itself as the
first step when no other files are required. Keep producer-only sources and
unavailable optional references out of the required list.

Use separate rows for the applicable checkout root, branch or detached state,
and HEAD. If a row cannot run in the recipient's environment, replace its
command with an em dash and give an explicit reason in Expected. List every
file used by the runnable rows under Verify Inputs. If none require files,
write `None — <reason>` as the entire contents of that section. A shell
command that checks a received report can establish its contents only.

````markdown
<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff -->
# Context Handoff — {YYYY-MM-DD}

## First Steps (Read in Order)
1. Read `CLAUDE.md` — project conventions and current phase
2. Read `AGENTS.md` — operating policy
3. Read `TODO.md` — task status and blockers

## Bootstrap Read Rule
Treat "read HANDOFF.md" as a `/pickup` bootstrap. Read every file in First Steps
before replying. The first substantive reply lists one checked entry and
one-line takeaway per file read, with missing required files identified.

## Session Summary

### What Was Done
{Completed work and which checks actually ran}

### Current State
- Producer checkout: {absolute root, branch or detached state, and HEAD, or reason unavailable}
- Recipient scope: {same checkout, named destination and revision, or unverified destination}
- Changes to preserve: {uncommitted session changes and unrelated changes}
- Last commit: {hash and message, or reason unavailable}

### What's Next
1. {First authorized action, or decision needed to choose}
2. {Next action and any dependency}

### Failed Approaches
{Relevant failed attempts, or N/A with a reason}

### Open Questions / Blockers
{Unresolved scope or missing evidence and the specific action that depends on it}

### Key Context
{Essential decisions, constraints, and evidence cutoff, with any private details removed}

## Last Exchange (Verbatim)
**Last user prompt:**
```
{available decision-bearing verbatim turns, safely redacted}
```

**Last assistant response:**
```
{available decision-bearing verbatim turns, safely redacted}
```

**Load-bearing earlier directives:**
{Available directives in order, or an explicitly labeled summary}

## Reference Files
| File or source | Purpose and availability |
|----------------|--------------------------|
| {recipient-relative file} | {what it corroborates} |
| {optional private source description} | Advisory — unavailable in recipient checkout; {reason} |

## Verify Inputs
1. `{repo-relative file}` — {runnable check that uses it}

## Verify Block
| Claim | Check command | Expected |
|-------|---------------|----------|
| Recipient checkout root | `git rev-parse --show-toplevel` | {confirmed root} |
| Recipient branch | `git branch --show-current` | {confirmed branch} |
| Recipient HEAD | `git rev-parse --verify HEAD` | {expected full hash} |
| {claim with delivered evidence} | `{read-only check}` | {exact relevant observation} |
| {claim dependent on absent evidence} | — | unverifiable here — {specific missing input} |
````

When the raw turns are unavailable, label them unavailable and include a
faithful summary outside the verbatim blocks. If the working tree is detached,
use a separate detached-state check such as `git rev-parse --abbrev-ref HEAD`
expecting `HEAD`. When there is no Git checkout or no committed HEAD, mark
the affected Git rows unavailable and verify the working directory and
available files separately.

## Confirmation

```text
Handoff written at {path}.

Files updated
- {artifact and any in-scope documentation changes}

Recipient file check
- {root inspected, confirmed manifest only, or producer-only evidence}
- {unavailable inputs and effect on the next action}

Last commit {hash and message, or reason unavailable}
Ignore policy {local, shared, or off}

To continue in the intended checkout, run /pickup or say "Read HANDOFF.md and continue".
```

## Quick and emergency variants

Use the same canonical sections and recipient validation. Shorten the narrative
to the completed change, current checkout state, and one or two resume steps.
For an interruption, record the exact next file or action and whether its edits
were left uncommitted. If an item is unknown, give the relevant reason.
