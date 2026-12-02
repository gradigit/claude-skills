# Changelog

## [1.8.0] - 2026-12-03

### Added
- Knowledge distill stage: in a repo with an okf knowledge base (AGENTS.md contains `<!-- okf:contract`), wrap
  runs `okf`'s distill mode after the instruction-doc stage and before the handoff, writing what the session
  established into the wiki from the session transcript. `--no-distill` skips it; elsewhere it is reported as
  skipped.

### Why
In those repos the docs-sync stage used to propose session learnings as CLAUDE.md/AGENTS.md lines, which the okf
contract routes to the wiki. A pre-registered test on six real sessions found that distilling the transcript made
knowledge that existed only in the chat answerable for later agents (15% to 91-97%). syncing-docs 2.7.0 leaves
that step to this stage.

## [1.7.0] - 2026-12-03

### Changed
- A stage that needs the user's decision (approving instruction-doc changes, an ambiguous scope, keeping an artifact, committing) asks during the run with the client's question tool, applies the answer and finishes. A declined proposal completes its stage as "declined".
- A pending approval is never the reason for "Wrap incomplete"; that is reserved for failed, unavailable or genuinely blocked stages.

### Why
Two consecutive wraps ended "incomplete" only because the instruction-doc proposal waited for approval in the report. The user expects a wrap to finish so they can clear context and run `/pickup`.

## [1.6.0] - 2026-12-01

### Added
- Preflight for model-invocable dependencies in the active client.
- Per-stage status, artifact paths, validation results, and separate Git outcomes.
- Explicit invocation guidance for Claude Code and Codex.

### Changed
- Reject conflicting `--no-handoff` and `--with-fresh` flags before any stage runs.
- Resolve the fresh producer independently and pass `--no-sync` only after a successful wrap sync.
- Report valid canonical output as the fallback when the fresh stage cannot complete.
- Require evidence from the actual producer to report a successful fresh bundle.

## [1.5.0] - 2026-06-20

### Added
- "Choosing the artifact shape" guidance (Step 4): when to use `--with-fresh` (the
  bundle) vs the default single canonical `HANDOFF.md`, so the shape is a deliberate
  choice rather than an accident of which flag was typed.
- Final summary now states the artifact shape produced and that `/pickup` consumes it;
  a coexisting older bundle is explicitly marked historical.

### Why
Closes gap NEW-B (producer shape depends on which command ran) surfaced by the session
audit and the P2 fixture probe.

## [1.4.0] - 2026-06-20

### Added
- Step 0: capture the verbatim last exchange first, before sync (so a compaction during the later steps cannot lose it)
- Documented the wrap↔pickup producer→consumer contract pair (`/wrap` closes a session, `/pickup` opens the next)

### Changed
- Step 3 now notes the handoff v3.0.0 mandatory `## Last Exchange (Verbatim)` + `## Verify Block` + schema marker that make the handoff consumable by `/pickup`

## [1.3.0] - 2026-02-21

### Changed
- Step 2 expanded from CLAUDE-only quality pass to instruction-doc quality flow (CLAUDE.md improvements + AGENTS.md parity mirror)
- Wrap summary now reports CLAUDE/AGENTS parity outcomes

## [1.2.0] - 2026-02-21

### Changed
- Updated `--with-fresh` behavior docs to target foldered handoff-fresh bundle path `.handoff-fresh/current/`

## [1.1.0] - 2026-02-21

### Added
- Explicit `/wrap` trigger in frontmatter
- Manual command contract (no implicit/side-channel invocation)
- `--with-fresh` flag to run `/handoff-fresh --no-sync` after standard wrap flow
- Optional fourth step for fresh-agent onboarding bundle generation

## [1.0.0] - 2026-02-07

### Added
- Initial version
- Chains syncing-docs → claude-md-improver → handoff
- `--no-handoff` flag for mid-session use
- `--quick` flag passed through to syncing-docs
- Compact wrap-complete summary
