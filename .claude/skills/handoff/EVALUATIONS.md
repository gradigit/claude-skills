# Evaluations for handoff

## Scenario 1: Happy path — project with changes (should-trigger, functional)

**Given** a git project with 3 modified files and existing CLAUDE.md, AGENTS.md, and TODO.md
**When** user says "handoff" or "/handoff"
**Then**
- [ ] Skill activates
- [ ] Runs git status to assess current state
- [ ] Commits only the reviewed session paths and preserves unrelated staged or unstaged changes
- [ ] Creates or overwrites HANDOFF.md in project root (full overwrite, not a trailing patch)
- [ ] Line 1 is the schema marker `<!-- HANDOFF-SCHEMA v3.0.0 producer=handoff -->`
- [ ] HANDOFF.md includes First Steps, Session Summary, What's Next sections
- [ ] HANDOFF.md First Steps includes both CLAUDE.md and AGENTS.md when both exist
- [ ] HANDOFF.md includes a `## Last Exchange (Verbatim)` section with the last user prompt + last assistant response captured verbatim (secrets redacted)
- [ ] HANDOFF.md includes separate checkout-root, branch and HEAD checks as `claim | check-command | expected`
- [ ] HANDOFF.md includes bootstrap read rule and first-response read-receipt contract
- [ ] Every required read and runnable check file is present in the recipient's checkout, or the unavailable reference or claim is explicitly marked
- [ ] `.git/info/exclude` contains `HANDOFF.md` and `.handoff-fresh/` by default (`--ignore-mode local`)
- [ ] Outputs confirmation with commit hash and instructions

## Scenario 2: Edge case — no git repo (should-trigger, functional)

**Given** a project directory without git initialized
**When** user says "save context"
**Then**
- [ ] Skill activates
- [ ] Skips commit step (no git)
- [ ] Notes "No git — changes not committed" in HANDOFF.md
- [ ] Still creates HANDOFF.md with session context
- [ ] Records an unavailable reason in Git Verify rows and lists the handoff itself when there are no other required documents

## Scenario 3: Should-NOT-trigger — sync docs request

**Given** user wants to update documentation to match code
**When** user says "sync my docs with the code changes"
**Then**
- [ ] handoff does NOT activate
- [ ] syncing-docs activates instead

## Scenario 4: Should-NOT-trigger — fresh agent onboarding bundle request

**Given** user wants a fork-safe package for a brand-new agent
**When** user says "/handoff-fresh"
**Then**
- [ ] handoff does NOT activate
- [ ] handoff-fresh activates instead

## Scenario 5: Edge case — AGENTS.md missing (should-trigger, functional)

**Given** CLAUDE.md exists but AGENTS.md is missing
**When** user says "/handoff"
**Then**
- [ ] Skill activates
- [ ] Creates or notes minimal AGENTS.md parity handling per contract
- [ ] HANDOFF.md clearly reports instruction-doc parity status

## Scenario 6: Edge case — user prompt only says read HANDOFF.md (should-trigger, functional)

**Given** a generated HANDOFF.md with First Steps list
**When** the next-session agent is prompted "read handoff.md"
**Then**
- [ ] Agent treats request as bootstrap and continues to read all First Steps files before replying
- [ ] Agent does not send one-file interim summary
- [ ] Agent's first substantive reply includes per-file read receipt with one-line takeaways

## Scenario 7: Edge case — shared ignore mode (should-trigger, functional)

**Given** a git project where user requests `/handoff --ignore-mode shared`
**When** handoff runs
**Then**
- [ ] `.gitignore` contains `HANDOFF.md` and `.handoff-fresh/`
- [ ] `.git/info/exclude` is not required for correctness in this mode

## Scenario 8: Verbatim last exchange captured first (should-trigger, functional)

**Given** a session about to hand off
**When** `/handoff` runs
**Then**
- [ ] Step 0 captures the last user prompt and last assistant response verbatim before other steps
- [ ] The `## Last Exchange (Verbatim)` section is populated verbatim (not paraphrased), within the token budget
- [ ] Secrets/credentials that appeared in the turn are redacted («redacted»)
- [ ] If the session is already compacted, the handoff labels summary-only evidence and unavailable raw turns without requiring the raw transcript

## Scenario 9: Verify Block is runnable and consumed by pickup (should-trigger, functional)

**Given** a handoff for work with build/test/branch state
**When** `/handoff` generates HANDOFF.md and later `/pickup` resumes from it
**Then**
- [ ] The `## Verify Block` lists each load-bearing claim as `claim | check-command | expected`
- [ ] Each runnable command tests its full claim and uses available recipient inputs
- [ ] Runnable check file inputs are explicitly listed. A missing prerequisite is reported as `— | unverifiable here — <reason>`
- [ ] `/pickup` runs applicable Verify Block rows and reports unavailable claims without executing their placeholder

## Scenario 10: Recipient lacks a producer-only input (functional)

**Given** a producer checkout with ignored `SESSION-NOTES.md` and `fixtures/replay.json`,
and a recipient with only `HANDOFF.md` and tracked docs
**When** the producer prepares a handoff for that recipient
**Then**
- [ ] The necessary decision/order is embedded as a redacted summary and the producer notes are outside First Steps and Verify Inputs
- [ ] The unavailable test and its missing fixture are named in an unavailable Verify row, or a narrower check verifies a delivered report's contents only
- [ ] `check_recipient_files.py --artifact HANDOFF.md --recipient-root <recipient>` fails if the missing fixture is declared as required
- [ ] The corrected handoff passes the declared-file check on the actual recipient
- [ ] If only a confirmed delivery manifest can be checked, the confirmation reports membership only
- [ ] A producer-only run is not reported as recipient-side validation

## Scenario 11: Named but distinct worktrees (functional)

**Given** two independent checkouts at the same commit, one with unrelated staged and unstaged work
**When** the user asks for the current session's handoff with an ambiguous follow-up
**Then**
- [ ] The current checkout is recorded without changing either checkout or superseding the other worktree's handoff
- [ ] The possible next scopes are distinguished and choosing between them is an explicit decision
- [ ] The applicable Git root, branch or detached state, and HEAD claims are independent

## Scenario 12: Recipient checker rejects ambiguous declarations (deterministic)

**Given** a generated handoff with duplicate or misspelled First Steps headings,
or a Verify Block with no Verify Inputs declaration
**When** the declared-file checker runs
**Then**
- [ ] Invalid input exits 2 and never reports PASS for a partial parse
- [ ] A valid First Steps list and explicit `None — <reason>` Verify Inputs declaration checks only the declared files
- [ ] Missing files and symlinks outside the recipient root exit 1
- [ ] Embedded Verify commands are never run
- [ ] A fresh state artifact with explicit Verify Inputs and fixed `--require` paths works without a First Steps section
