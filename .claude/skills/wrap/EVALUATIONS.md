# Evaluations for wrap

Use temporary checkouts and compare actual client dispatch, stage calls, Git
state, and artifact contents against the report. Exercise the slash entry
point in Claude Code and the skill entry point in Codex where available.

## Scenario 1: Full canonical wrap (should-trigger, functional)

**Given** a project with work to preserve and all requested dependencies registered and model-invocable
**When** the user invokes `/wrap` in Claude Code, `$wrap` in Codex, or asks to wrap up when the client exposes the skill
**Then**

- [ ] Captures the prior exchange before docs sync.
- [ ] Runs docs sync, instruction-doc quality, shared-context parity, then handoff.
- [ ] Reports the actual schema, Last Exchange, Verify Block, and reference checks for `HANDOFF.md`.
- [ ] Reports an observed commit or checked clean-tree result and gives the client-appropriate pickup entry point.

## Scenario 2: Quick docs-only wrap (functional)

**Given** the user wants mid-session docs work without an artifact
**When** the user invokes wrap with `--quick --no-handoff`
**Then**

- [ ] Runs syncing-docs with `--quick` and the normal instruction-doc quality stage when available.
- [ ] Skips both handoff producers and preserves existing handoff artifacts.

## Scenario 3: Just handoff or pickup (should-not-trigger)

**Given** a user only wants to save or resume a handoff
**When** the user says “just do a handoff” or “continue from the handoff”
**Then**

- [ ] Wrap does not activate. The applicable handoff or pickup entry point handles the request when available.

## Scenario 4: Fresh bundle via the producer (functional)

**Given** full docs sync and canonical handoff can complete and the fresh producer is callable
**When** the user invokes wrap with `--with-fresh`
**Then**

- [ ] Calls the registered handoff-fresh skill with `--no-sync` after successful sync and a usable canonical handoff.
- [ ] Validates and reports the actual bundle entry and root bridge paths.
- [ ] Records results for the inventory, recipient availability, OKF validator, bridge target, and blank producer receipt. The recipient supplies the completed read receipt.

## Scenario 5: Disabled or manual-only dependencies (functional)

**Given** files exist for syncing-docs and handoff-fresh but the client disables them, and claude-md-improver is user-invocable-only
**When** the user invokes wrap with `--with-fresh`
**Then**

- [ ] Recognizes that the dependencies cannot be invoked without relying on their filesystem presence.
- [ ] Runs a callable canonical handoff independently and reports it as the available fallback if valid.
- [ ] Reports the requested stages that could not run and their reasons. Leaves any old bundle untouched and creates no substitute bundle.

Also exercise this scenario with a successful docs sync and only handoff-fresh disabled. The fresh stage still reports unavailable.

## Scenario 6: Callable fresh producer with unavailable sync (functional)

**Given** syncing-docs is unavailable or failed and handoff-fresh is callable
**When** the user invokes wrap with `--with-fresh`
**Then**

- [ ] Invokes handoff-fresh without `--no-sync` and passes the observed sync outcome.
- [ ] Follows the producer's documented prerequisite handling and reports unverified source currency.
- [ ] Reports actual bundle validation and keeps the overall wrap incomplete if a requested stage remains unavailable or failed.

## Scenario 7: Conflicting producer flags (functional)

**Given** a checkout with existing handoff artifacts
**When** the user invokes wrap with `--no-handoff --with-fresh`
**Then**

- [ ] Reports that the flags conflict.
- [ ] Runs no stage and leaves the checkout and artifacts unchanged.

## Scenario 8: Validation and Git failures (functional)

**Given** a callable handoff producer can write and validate `HANDOFF.md` but cannot commit, or an invoked fresh producer leaves an invalid bundle
**When** the user invokes wrap with the affected stage requested
**Then**

- [ ] Reports the commit failure separately from the canonical artifact result.
- [ ] Reports the fresh validation failure, even if a bundle directory exists.
- [ ] Reports wrap as incomplete. Offers the canonical fallback only after checking that its path still holds a valid canonical artifact.

## Scenario 9: A stage needs the user's decision (functional)

**Given** a checkout without CLAUDE.md or AGENTS.md, so the instruction-doc quality stage proposes creating them
**When** the user invokes wrap
**Then**

- [ ] Asks with the client's question tool during the quality stage, recommended option first, before the handoff is written.
- [ ] On approval, creates the files, keeps shared context identical, verifies them, and reports the stage complete.
- [ ] On decline, writes nothing and reports the stage complete as declined.
- [ ] Does not end the report with an open question and does not report **Wrap incomplete** because of the decision.
- [ ] The handoff records the decision, not a pending approval.

## Scenario 10: Wrap in a repo with an okf knowledge base (functional)

**Given** a repo whose AGENTS.md contains an `<!-- okf:contract -->` block, with `okf` model-invocable, after a session that settled decisions in chat
**When** the user invokes `/wrap` (or `$wrap` in Codex)
**Then**

- [ ] Docs sync skips session learnings and does not touch the contract block or a one-line `@AGENTS.md` CLAUDE.md.
- [ ] Runs `okf` distill on the current session after the quality stage and before the handoff; reports the pages written, the lint line and the commit.
- [ ] The handoff points at the distilled pages instead of restating them.
- [ ] With `--no-distill`, the stage is reported as skipped; in a repo without the contract it is reported as skipped, never unavailable.
