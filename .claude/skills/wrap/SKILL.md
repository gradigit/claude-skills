---
name: wrap
description: Coordinates end-of-session documentation sync, an instruction-doc quality pass, a knowledge distill into the okf wiki in repos that have one, and a handoff, with an optional fresh onboarding bundle. Captures the prior exchange and reports which requested stages ran and what they produced. Use when the user explicitly asks to wrap up the session, including /wrap in Claude Code and $wrap in Codex. Use handoff alone to save context or pickup to resume.
license: MIT
metadata:
  version: "1.8.0"
  author: gradigit
  updated: "2026-12-03"
  tags:
    - session
    - workflow
    - automation
  triggers:
    - "/wrap"
    - "$wrap"
    - "wrap up"
    - "wrap"
    - "end session"
    - "session wrap"
---

# Wrap

Run only on an explicit request to wrap up. Use `/wrap` in Claude Code or the
`$wrap` skill in Codex. Natural-language requests can activate an available
skill. An instruction to save a handoff alone goes to `handoff`, and a
request to resume goes to `pickup`. Wrap installs no automatic hooks.

## Arguments

| Argument | Requested work |
| --- | --- |
| None | Full docs sync, instruction-doc quality pass, knowledge distill (okf repos only), canonical handoff |
| `--quick` | Pass `--quick` to `syncing-docs`. The other requested stages keep their normal scope. |
| `--no-handoff` | Docs sync and instruction-doc quality only. Skip both handoff producers. |
| `--with-fresh` | Request a fresh onboarding bundle after the canonical handoff stage. |
| `--no-distill` | Skip the knowledge distill stage in an okf repo. |

`--no-handoff` and `--with-fresh` conflict. If both are present, explain the
conflict and stop before running any stage or changing files.

## Workflow

- [ ] Parse flags and reject conflicts.
- [ ] For a requested handoff, capture the prior exchange before running sync or other stages.
- [ ] Preflight the requested stages using the active client's skill catalog.
- [ ] Ask the user about any decision a stage needs, apply the answer, and finish that stage.
- [ ] Run docs sync, instruction-doc quality, knowledge distill (okf repos), canonical handoff, and requested fresh bundle in that order.
- [ ] Verify what was produced and report each stage's outcome.

## Capture the prior exchange

Capture the preceding user prompt and assistant response verbatim in working
notes before sync or other long steps. Pass that capture and any earlier
directive needed to resume to the producer per its Last Exchange contract. If the raw
turns are unavailable, preserve what is available and identify it accurately
as an excerpt or summary. Preserve the producer's redaction requirements.

## Preflight the requested stages

Use the active client's model-visible skill list or native skill lookup to
resolve each dependency. Availability means the current session can invoke it
or load its instructions through the client-discovered skill entry. Use
that evidence over filesystem presence or a user-only menu entry. Leave
disabled and user-invocable-only dependencies alone. If availability is
unknown, report that and continue with independent stages that are available.

| Stage | Dependency |
| --- | --- |
| Docs sync | `syncing-docs`. If it invokes `managing-doc-manifest`, resolve that skill the same way. Record any direct manifest update allowed by syncing-docs as such. |
| Instruction-doc quality | `claude-md-improver`. Use its registered plugin entry when the client exposes one. |
| Knowledge distill | `okf` (its distill mode), only in an okf repo — AGENTS.md contains `<!-- okf:contract` — and unless `--no-distill` |
| Canonical handoff | `handoff`, unless `--no-handoff` |
| Fresh bundle | `handoff-fresh`, only for `--with-fresh` |

A successful lookup is a preflight result. Credit a stage only after its
instructions ran and its results were checked. Keep running independent
stages when one is unavailable or fails. Do not install or enable dependencies
during wrap.

## Resolve decisions during the wrap

The user runs wrap so they can clear context and resume with `/pickup`. A
report that ends in an open question defeats that, so a stage that needs the
user's choice asks during the run. Examples are approving new or changed
instruction docs, an ambiguous scope or target checkout, keeping or replacing
an artifact, or whether to commit.

- Ask at that point with the client's question tool: AskUserQuestion in Claude
  Code, or Codex's user-question tool. Put the recommended option first and
  make each question self-contained.
- Apply the answer, then finish the stage. An approved change is made and
  verified. A declined change completes the stage as "declined", with nothing
  written.
- Ask before writing the handoff, so the handoff records the decision instead
  of an open question.
- Batch related decisions into one question call where possible.
- Only when the question tool is unavailable, or the user dismisses the
  question without answering, report the stage as blocked on that decision.

A pending approval is never the reason for **Wrap incomplete**.

## Run the stages

1. **Docs sync.** Invoke `syncing-docs` in full mode, or quick mode if requested.
   Record the actual scope, fixes and outstanding checks.
2. **Instruction-doc quality.** Run `claude-md-improver` and mirror approved
   shared improvements into AGENTS.md while preserving platform-specific
   instructions. Get approval for its proposals during the stage (see Resolve
   decisions during the wrap), apply what is approved, and report parity
   problems. An independently
   performed comparison of CLAUDE.md and AGENTS.md can be reported as a
   comparison. It does not complete the quality stage.
3. **Knowledge distill** (okf repos only). Invoke `okf` with `distill current` (`/okf distill` in Claude Code,
   `$okf distill` in Codex). It writes what this session established (decisions and reasons, the user's
   instructions, findings, dead ends, open items) into the wiki from the session transcript, logs it and commits
   the wiki pages. Run it after the instruction-doc stage and before the handoff, so the handoff can point at
   the pages instead of restating them. Record the pages written, the lint line and the commit. In a repo
   without an okf contract, mark the stage skipped (not unavailable). The docs-sync stage leaves session
   learnings to this stage in an okf repo.
4. **Canonical handoff.** Invoke `handoff` for the canonical snapshot in the
   current checkout, passing the captured exchange. Wrap coordinates any
   requested fresh bundle in the next stage. Record the output path and the
   producer's checks, including the schema marker, Last Exchange, Verify
   Block, and the recipient's available references and verification inputs.
   Report the Git result separately, using observed outcomes such as commit
   created, checked clean tree with no commit needed, or commit failed. A usable artifact and a failed
   commit make this stage partial. Report any preexisting bundle's status
   from the actual artifact order, without deleting it.
5. **Fresh bundle.** Run only for `--with-fresh`. Mark this stage unavailable
   if the session cannot invoke `handoff-fresh`, regardless of earlier
   outcomes. If it is callable, invoke the producer with the captured
   exchange. Pass `--no-sync` only after a successful wrap docs sync in the
   requested mode. Otherwise provide the known sync availability or failure
   and follow the fresh producer's own prerequisite handling. Keep the sync
   result and any unverified source currency visible. A canonical handoff
   failure is separate from the fresh producer's result. Report the resulting
   bundle entry and root bridge paths, plus the producer's completeness,
   recipient availability, and OKF validation results. Confirm the bridge
   points to the produced bundle and the producer receipt remains blank. A
   completed consumer receipt is a pickup check and must come from the next
   reader.

Only the real `handoff-fresh` producer generates the requested bundle. When it
is disabled, unavailable, or fails validation, do not hand-build a substitute
or present existing or incomplete output as a successful fresh bundle. If the
canonical handoff is still present and valid, identify it as the available
fallback. Check the path again after any failed bundle attempt before
directing the next reader to it.

## Report the outcome

Report each requested stage as complete, partial, unavailable, blocked, or
failed, with the specific reason and any recorded checks. Mark stages omitted
by flags as skipped. Report which artifact actually exists, where it is, and
which validation ran and passed or failed. Identify the file set that was
checked and any limits on recipient availability. Only use **Wrap complete**
when every requested stage completed. Decisions were asked during the run, so a
declined proposal still completes its stage. Otherwise
say **Wrap incomplete** and identify the verified output available for reuse.

For a usable canonical handoff or a validated fresh bundle, name the next
reader entry point for the user's client. Use `/pickup` in Claude Code or
`$pickup` in Codex.

## Example

User asks for `$wrap --with-fresh` in Codex. The docs sync and canonical
handoff pass. The quality and fresh skills are unavailable.

```text
Wrap incomplete

Docs sync — complete. Full sync ran and reported no drift.
Instruction-doc quality — unavailable. The quality skill is absent from this session's catalog.
Knowledge distill — skipped. No okf knowledge base in this repo.
Canonical handoff — complete. HANDOFF.md passed the producer's schema and reference checks. The Git tree was clean.
Fresh bundle — unavailable. The session could not invoke handoff-fresh.

Resume from HANDOFF.md with $pickup.
```

## Self-Evolution

Update this skill when:

1. **New end-of-session skill added** — Add the stage and its dependencies to the chain.
2. **Ordering issue** — Adjust the sequence and preserve the prior exchange before long steps.
3. **Fresh-agent flow changes** — Update `--with-fresh` and the artifact validation.
4. **Instruction-doc drift** — Tighten the shared-context parity pass.
5. **Misreported outcome** — Add a case for the unavailable dependency, failed check, or unusable output.

The latest version is 1.8.0. See [EVALUATIONS.md](EVALUATIONS.md) for regression
scenarios and [CHANGELOG.md](CHANGELOG.md) for the release history.
