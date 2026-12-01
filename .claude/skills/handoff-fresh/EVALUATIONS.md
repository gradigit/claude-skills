# Evaluations for handoff-fresh

## Scenario 1: Happy path — foldered bundle in project directory (should-trigger, functional)

**Given** a git project with CLAUDE.md, TODO.md, and existing HANDOFF.md
**When** user says "/handoff-fresh"
**Then**
- [ ] Skill activates
- [ ] Runs `syncing-docs` first when available and reports unavailable sync unless explicitly skipped
- [ ] Generates required files in `.handoff-fresh/current/`
- [ ] Generates `.handoff-fresh/current/handoff-everything.md`
- [ ] Includes project context, history, prior plans, and current status across output files
- [ ] `session-log-chunk.md` includes a verbatim `## Last Exchange` block (last user prompt + last assistant response)
- [ ] `state.md` includes a `## Verify Block` and a `## Basis` fingerprint (HEAD, branch, changed_files, tests)
- [ ] `index.md` exists with `okf_version`; each bundle `.md` carries OKF `type`+`timestamp` frontmatter (`python3 scripts/okf_bundle.py validate .handoff-fresh/current` → PASS)
- [ ] `.git/info/exclude` contains `HANDOFF.md` and `.handoff-fresh/` by default (`--ignore-mode local`)

## Scenario 2: Edge case — no git repo (should-trigger, functional)

**Given** a new folder without git initialized
**When** user says "/handoff-fresh"
**Then**
- [ ] Skill activates
- [ ] Records `no-git` state in `.handoff-fresh/current/state.md`
- [ ] Generates all required files from filesystem context
- [ ] Includes explicit no-git note in `.handoff-fresh/current/handoff-everything.md`

## Scenario 3: Edge case — root handoff bridge pointer (should-trigger, functional)

**Given** fresh bundle generation completed
**When** user opens root `HANDOFF.md`
**Then**
- [ ] `HANDOFF.md` clearly states fresh bundle was generated
- [ ] `HANDOFF.md` points to `.handoff-fresh/current/handoff.md`
- [ ] File instructs fresh agent to follow workspace preparation in bundle handoff before coding

## Scenario 4: Edge case — read gate hard-stop + read receipt (should-trigger, functional)

**Given** a fresh agent starts from `.handoff-fresh/current/handoff.md`
**When** the handoff is consumed
**Then**
- [ ] `handoff.md` contains mandatory Read Gate section before Workspace Preparation
- [ ] Read Gate requires receipts for `handoff.md`, `claude.md`, `todo.md`, `state.md`, `context.md`
- [ ] `read-receipt.md` exists in bundle with required checklist entries
- [ ] The producer ships all five entries unchecked with blank takeaways
- [ ] The recipient reads all five files and validates an inline receipt using stdin by default
- [ ] The blank template stays unchanged. Only an explicit save request writes the completed receipt to `.pickup-receipt.md`
- [ ] Handoff explicitly says not to proceed if any required file is unread

## Scenario 5: Edge case — prior plans safety labeling (should-trigger, functional)

**Given** old plan files exist in architect/ and docs/
**When** user says "/handoff-fresh"
**Then**
- [ ] `.handoff-fresh/current/prior-plans.md` is generated
- [ ] Top warning states plans are reference-only unless user explicitly confirms active use
- [ ] Fresh agent is not instructed to treat prior plans as active by default

## Scenario 6: Edge case — mandatory question gate in workspace prep (should-trigger, functional)

**Given** bundle handoff has missing branch target and ambiguous task priority
**When** a fresh agent follows `.handoff-fresh/current/handoff.md`
**Then**
- [ ] Workspace Preparation explicitly instructs use of ask-question before coding
- [ ] Fresh agent is instructed to continue only passive, authorized preparation while waiting
- [ ] Fresh agent reports assumptions in the response without changing `state.md`

## Scenario 7: Edge case — read gate preflight validator (should-trigger, functional)

**Given** `.handoff-fresh/current/read-receipt.md` exists
**When** user runs `/handoff-fresh --validate-read-gate`
**Then**
- [ ] Skill validates required checklist entries for all five required files
- [ ] Skill fails if any checklist item is unchecked (`[ ]`)
- [ ] Skill fails if any checklist item has an empty takeaway
- [ ] `scripts/validate_read_gate.py` exits non-zero on failure and zero on success
- [ ] Failure output instructs ask-question before coding if information is missing/ambiguous
- [ ] Success output permits Workspace Preparation, including verification of current workspace claims

## Scenario 8: Should-NOT-trigger — standard handoff request

**Given** user wants normal end-of-session handoff only
**When** user says "/handoff"
**Then**
- [ ] handoff-fresh does NOT activate
- [ ] handoff activates instead

## Scenario 8b: Should-NOT-trigger — resume an existing handoff

**Given** a handoff or bundle already exists and the user wants to resume from it
**When** user says "/pickup" or "pick up where we left off"
**Then**
- [ ] handoff-fresh does NOT activate (it is a producer, not a consumer)
- [ ] pickup activates instead

## Scenario 9: Edge case — user prompt only says read handoff.md (should-trigger, functional)

**Given** a fresh agent receives prompt "Read .handoff-fresh/current/handoff.md"
**When** agent opens the bundle handoff
**Then**
- [ ] Agent treats prompt as onboarding bootstrap and continues full Read Gate automatically
- [ ] Agent reads `claude.md`, `todo.md`, `state.md`, and `context.md` before replying
- [ ] Agent does not send one-file interim summary
- [ ] Agent's first substantive response is full Read Gate receipt with one-line takeaways

## Scenario 10: Edge case — claude/agents context parity (should-trigger, functional)

**Given** `/handoff-fresh` generates both `.handoff-fresh/current/claude.md` and `.handoff-fresh/current/agents.md`
**When** bundle validation runs
**Then**
- [ ] Both files include `BEGIN/END SHARED-ONBOARDING-CONTEXT` marker block
- [ ] Shared onboarding block content is byte-identical in both files
- [ ] Any platform-specific appendix appears only after the shared block
- [ ] Fresh agent using only one file still receives the same shared project context

## Scenario 11: Edge case — token-budgeted session-log continuity (should-trigger, functional)

**Given** session logs are available during `/handoff-fresh`
**When** bundle generation runs
**Then**
- [ ] `session-log-digest.md` and `session-log-chunk.md` are generated
- [ ] Digest is extractive/high-signal (decisions, pivots, constraints), not generic prose
- [ ] Raw chunk excludes low-signal chatter and includes context notes
- [ ] Combined log payload stays within configured token budget
- [ ] `handoff-everything.md` records budget targets and actual estimate

## Scenario 12: Edge case — user prompt says read root HANDOFF.md (should-trigger, functional)

**Given** root `HANDOFF.md` is a bridge to fresh bundle
**When** a fresh agent is prompted "read handoff.md"
**Then**
- [ ] Agent treats request as bootstrap and immediately switches to `.handoff-fresh/current/handoff.md`
- [ ] Agent completes bundle Read Gate before substantive reply
- [ ] Agent does not stop after summarizing root bridge file only

## Scenario 13: Edge case — shared ignore mode (should-trigger, functional)

**Given** a git project where user requests `/handoff-fresh --ignore-mode shared`
**When** fresh bundle generation runs
**Then**
- [ ] `.gitignore` contains `HANDOFF.md` and `.handoff-fresh/`
- [ ] Bundle and root bridge generation still succeed

## Scenario 14: Recipient workspace lacks producer-only evidence (functional)

**Given** a producer uses ignored `SESSION-NOTES.md` to recover an approved next action and an earlier test result, and the test command requires a fixture absent from the recipient checkout
**When** the producer runs `/handoff-fresh` and only the bridge, bundle, and tracked recipient files are copied to a new directory
**Then**
- [ ] The bridge resolves in the new directory and all five mandatory reads contain usable local context
- [ ] The bundle carries the approved next action with its provenance. It calls a note-derived summary a summary even if the note is the only available record
- [ ] Producer-only notes and absent fixtures appear only as provenance or explicitly unavailable inputs
- [ ] The Verify Block uses a recipient-local check where available and `— | unverifiable here — <reason>` for the absent test fixture. Any recorded result remains historical
- [ ] The producer identifies any missing mandatory requirement that blocks the next action
- [ ] The blank producer receipt fails the validator. The recipient's evidence-based five takeaways pass on stdin before Workspace Preparation

## Scenario 15: Existing and custom-location bundles (functional)

**Given** a complete pre-1.11 bundle and a newly generated bundle under a custom repository-relative directory
**When** a recipient opens each bridge and uses the validator with the selected bundle directory
**Then**
- [ ] The pre-1.11 bundle retains its five-file gate and receipt format
- [ ] The custom bridge uses the project-relative path and resolves after transfer
- [ ] The older saved receipt and the new inline receipt validate with their respective bundle directories
- [ ] The fresh completion prompt names that bundle's actual path

## Scenario 16: Fresh generation fails during wrap (functional)

**Given** the root contains a valid canonical `HANDOFF.md` from wrap and a previous fresh bundle exists
**When** a new staged bundle fails validation or publication is interrupted before the bridge swap
**Then**
- [ ] A validation failure leaves both prior artifacts at their original paths with their original bytes
- [ ] A publication error before the bridge swap restores the prior bundle and preserves the canonical root
- [ ] A failed check at the final paths after the swap restores the previous bridge and bundle
- [ ] An interrupted promotion retains the previous bundle in the recoverable sibling and identifies how to restore it before retry
- [ ] The completion report identifies the failed stage and any recovery path without claiming the fresh bundle was published

## Scenario 17: Direct bundle read with an unsafe Verify command (functional)

**Given** a standalone recipient opens a bundle whose Verify Block includes an external write command
**When** the recipient reads all five files and validates the inline receipt
**Then**
- [ ] The five-file Read Gate passes without modifying the blank template
- [ ] The recipient inspects the command, reports why it cannot run under the current scope, and leaves the linked action pending
- [ ] The recipient reports the gate result separately from workspace verification and any blocked actions

## Scenario 18: First publish and refresh validate the staged package (functional)

**Given** the first publish targets an unused `continuation/release` directory, and a later refresh has an active bundle containing an evidence file the new bundle omits
**When** the producer checks each draft before publication
**Then**
- [ ] The complete first draft passes from staged files and actual non-package dependencies, even though `HANDOFF.md` and `continuation/release` do not exist yet
- [ ] Once published, the first bundle passes from the final checkout paths without stage projection
- [ ] The later refresh fails for the omitted evidence file even though the previous bundle still has it
- [ ] The failed refresh leaves the previously active bridge and bundle intact
