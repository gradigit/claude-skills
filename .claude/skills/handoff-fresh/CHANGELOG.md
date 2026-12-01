# Changelog

## [1.11.0] - 2026-12-01

### Added
- Recipient preflight for the bridge, mandatory reads and Verify command inputs. Unavailable checks retain the evidence gap and related blockers.
- Staged publication that checks projected files independently of the active package, rechecks actual paths after putting the bridge in place, and restores previous outputs if checks fail.

### Fixed
- Kept producer-only evidence out of required paths and labeled summarized or unavailable exchanges.
- Routed consumption through pickup when available with a standalone inline receipt path and opt-in persistence. Kept validation of saved legacy receipts.
- Used project-relative bridge paths for bundles under the project root and clarified transfer requirements for ignored or external output.

## [1.10.0] - 2026-06-20

### Added
- Verbatim `## Last Exchange` block in `session-log-chunk.md` (last user prompt + last assistant response + load-bearing directives), exempt from the chatter/dedup filter — the resume anchor `/pickup` reads first
- `## Verify Block` (`claim | check-command | expected`) and `## Basis` fingerprint (HEAD, branch, changed_files, tests) in `state.md`, so `/pickup` can verify the bundle is still true via basis-diff
- OKF-lite layer: per-file YAML frontmatter (`type` + `timestamp` + handoff extension keys), a bundle-root `index.md` with `okf_version: 0.1`, and an optional append-only `log.md`. Emitted/validated by the local pyyaml-only `scripts/okf_bundle.py` (no dependency on the upstream OKF package; no 4-required-key strict validation — the spec requires only `type`)

### Changed
- `scripts/validate_read_gate.py` generalized with `--required-list` and `--required-from-firststeps` (shared with `/pickup`; bundle 5-file default unchanged)
- Step 9 bundle validation checks the new verbatim block, Verify Block, Basis, and OKF frontmatter/index

## [1.9.0] - 2026-02-22

### Added
- `--ignore-mode <local|shared|off>` argument to control handoff artifact ignore policy
- Default local ignore behavior for `HANDOFF.md` and `.handoff-fresh/` to reduce untracked-noise during normal development

### Changed
- Bundle validation now checks ignore-entry presence when ignore mode is enabled

## [1.8.0] - 2026-02-21

### Changed
- Root `HANDOFF.md` bridge now explicitly treats "read HANDOFF.md" as bootstrap to switch into bundle handoff immediately
- Validation requirements now enforce bridge bootstrap wording presence

## [1.7.0] - 2026-02-21

### Added
- Token-budgeted session-log continuity artifacts: `session-log-digest.md` and `session-log-chunk.md`
- Configurable token budget arguments for log continuity payload
- High-signal selection rules (decisions, pivots, constraints, blockers) and low-signal exclusions

### Changed
- `handoff-everything.md` now includes session-log budget summary metadata

## [1.6.0] - 2026-02-21

### Added
- Mandatory `claude.md`/`agents.md` shared-context parity contract
- Required `SHARED-ONBOARDING-CONTEXT` marker block in both files
- Validation checks for byte-identical shared block content between both files

### Changed
- Root bridge guidance now explicitly requires full Read Gate before reply, no interim one-file summary, and preflight validator before Workspace Preparation

## [1.5.0] - 2026-02-21

### Added
- Bootstrap/autostart Read Gate rule for prompts that only request reading bundle `handoff.md`
- First-response contract requiring full Read Gate receipt before any interim summary

## [1.4.2] - 2026-02-21

### Changed
- Clarified `--validate-read-gate` as an agent-internal preflight step
- Updated guidance text to avoid implying users must run validator manually

## [1.4.1] - 2026-02-21

### Added
- Executable validator script at `scripts/validate_read_gate.py`
- Script-level PASS/FAIL output and exit codes for Read Gate preflight enforcement

## [1.4.0] - 2026-02-21

### Added
- Explicit `--validate-read-gate` preflight mode for `/handoff-fresh`
- Pass/fail validation rules for `read-receipt.md` checklist completion and non-empty takeaways
- Bundle handoff template instruction to run read-gate validator before coding

## [1.3.0] - 2026-02-21

### Added
- Mandatory Read Gate hard-stop section in bundle `handoff.md`
- Required read receipt checklist format with one-line takeaway per required file
- Required `read-receipt.md` artifact in fresh bundle
- Explicit “do not proceed if unread” rule before workspace prep/coding

## [1.2.0] - 2026-02-21

### Added
- Mandatory Question Gate guidance in bundle `handoff.md` workspace prep
- Explicit ask-question requirement when required information is missing or ambiguous
- Root `HANDOFF.md` bridge instruction to ask questions before coding if prep is blocked

## [1.1.0] - 2026-02-21

### Added
- Default bundle output directory `.handoff-fresh/current/` under project root
- Optional `--archive` mode to snapshot previous bundle into `.handoff-fresh/archive/<timestamp>/`
- Mandatory "Workspace Preparation" section in bundle `handoff.md`
- Root `HANDOFF.md` bridge note pointing fresh agents into bundle handoff path

### Changed
- Fresh-agent onboarding contract now prefers foldered bundles instead of writing all files directly in root

## [1.0.0] - 2026-02-21

### Added
- Initial release of `handoff-fresh`
- Explicit `/handoff-fresh` manual command contract
- Fork-safe onboarding bundle generation in project root
- Required file outputs: `claude.md`, `agents.md`, `todo.md`, `handoff.md`, `context.md`, `reports.md`, `artifacts.md`, `state.md`, `prior-plans.md`
- Mandatory `handoff-everything.md` full raw path/output artifact
- Reference-only safety rule for `prior-plans.md`
