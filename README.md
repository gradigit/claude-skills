# claude-skills

Opinionated workflow tools for [Claude Code](https://code.claude.com) that I built and refined through daily use. They handle session management, project documentation, and skill development. They work best as a set, but individual skills can be used standalone where noted.

## Installation

### One-liner

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/gradigit/claude-skills/main/install.sh)
```

The one-line installer targets Claude Code. For Codex continuity skills, see [client-specific install paths](INSTALL.md#continuity-skills-by-client).

Install everything non-interactively:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/gradigit/claude-skills/main/install.sh) --all
```

### AI-guided install

Copy this prompt into Claude Code, Codex, or any AI coding agent:

```
Install skills from https://github.com/gradigit/claude-skills — read INSTALL.md and follow the install wizard.
```

The agent will walk you through language selection, skill picking, and installation interactively. Full wizard steps: [INSTALL.md](INSTALL.md)

### Manual install

#### Option 1: Clone into a project (project-level)

```bash
# Clone into your project — skills are auto-discovered
git clone https://github.com/gradigit/claude-skills.git /tmp/claude-skills
mkdir -p your-project/.claude/skills your-project/.claude/commands
cp -r /tmp/claude-skills/.claude/skills/* your-project/.claude/skills/
cp -r /tmp/claude-skills/.claude/commands/* your-project/.claude/commands/
```

#### Option 2: Install globally (all projects)

```bash
git clone https://github.com/gradigit/claude-skills.git /tmp/claude-skills
mkdir -p ~/.claude/skills ~/.claude/commands
cp -r /tmp/claude-skills/.claude/skills/* ~/.claude/skills/
cp -r /tmp/claude-skills/.claude/commands/* ~/.claude/commands/
```

#### Option 3: Use as additional directory

```bash
git clone https://github.com/gradigit/claude-skills.git ~/claude-skills
# Then in Claude Code:
claude --add-dir ~/claude-skills
```

## Skills

### Meta / Skill Tooling

| Skill | Version | Description |
|-------|---------|-------------|
| [creating-skills](.claude/skills/creating-skills/) | 4.0.0 | Creates new skills through adaptive interviewing or autonomous generation |
| [updating-skills](.claude/skills/updating-skills/) | 2.0.0 | Systematic workflow for modifying skills with version bumps and audits |
| [auditing-skills](.claude/skills/auditing-skills/) | 2.0.0 | Validates skills against the Agent Skills spec and best practices |
| [testing-skills](.claude/skills/testing-skills/) | 1.0.0 | Three-tier evaluation of skills (triggering, functional, performance) |

These four form a lifecycle: create a skill, update it as you iterate, audit it for quality, test it with evaluations. `updating-skills` references `creating-skills` for spec compliance and `auditing-skills` for the validation checklist. `testing-skills` runs EVALUATIONS.md scenarios to verify skill behavior.

### Session Management

| Skill | Version | Description |
|-------|---------|-------------|
| [handoff](.claude/skills/handoff/) | 3.2.0 | Creates HANDOFF.md so new sessions can pick up where the last one left off — incl. a verbatim last-exchange section and a machine-runnable verify block (defaults to local git-ignore for handoff artifacts) |
| [handoff-fresh](.claude/skills/handoff-fresh/) | 1.11.0 | Builds a fork-safe onboarding bundle for a brand-new agent in forked/new-folder repos; OKF-lite bundle layout + verbatim/verify artifacts (defaults to local git-ignore for bundle artifacts) |
| [pickup](.claude/skills/pickup/) | 1.3.0 | The **consumer** counterpart: reads whatever handoff/handoff-fresh/wrap wrote, enforces full read + receipts, replays the verbatim last exchange, and runs a verify-still-true gate before acting |
| [syncing-docs](.claude/skills/syncing-docs/) | 2.7.0 | Detects drift between code and project state files, fixes owned docs (CLAUDE.md + AGENTS.md); in okf repos leaves session learnings to the wiki |
| [managing-doc-manifest](.claude/skills/managing-doc-manifest/) | 1.0.0 | Creates `.doc-manifest.yaml` — a registry of docs and their code references |
| [wrap](.claude/skills/wrap/) | 1.8.0 | Coordinates available closeout stages and reports their verified results. Distills the session into the okf wiki in repos that have one. Can request a fresh bundle. |

During work, `syncing-docs` keeps documentation in sync with code. At closeout, `wrap` runs the available docs sync, instruction-doc quality, knowledge distill (repos with an okf wiki), and canonical handoff stages in order. The default artifact target is a root `HANDOFF.md` for continuing in the current checkout. Request `--with-fresh` to add a bundle for a fresh recipient. The report lists completed and unavailable stages, artifact paths, and actual validation results.

In the next session, invoke `pickup` with the syntax below. It selects the applicable handoff, accounts for required reads, restores the captured exchange, and verifies state before action. “Read HANDOFF.md and continue” can activate pickup when the client exposes it for model invocation.

Claude Code sessions are ephemeral, but project context shouldn't be. These skills maintain CLAUDE.md, AGENTS.md, TODO.md, HANDOFF.md, and `.doc-manifest.yaml` as persistent state files that survive `/clear` and crashes.

### Knowledge Base

| Skill | Version | Description |
|-------|---------|-------------|
| [okf](.claude/skills/okf/) | 2.4.0 | Bootstraps + maintains OKF/LLM-wiki agent knowledge bases in any repo (Karpathy LLM-wiki × Open Knowledge Format v0.3, validator-conformant, with `migrate-v03`). Auto-detects state → bootstrap / repair / migrate / update / lint / audit; AGENTS.md contract ("the code wins") with a one-line `@AGENTS.md` CLAUDE.md (agent-agnostic); stdlib lint plus Claude Code and Codex hooks, git hooks and CI, each named honestly for what it enforces; per-session Stop check, advisory by default; review anchor that never skips unreviewed code; `upgrade-check` that protects locally patched machinery; read-only truth check and an optional run of the upstream OKF validator in `/okf audit`; `/okf distill` writes what a Claude Code or Codex session established into the wiki from its transcript; durability warnings for uncommitted wiki edits; 230-assertion regression suite |

Born from a 100+-agent research and adversarial-review campaign: deep research on the LLM-wiki/OKF ecosystem, three rounds of adversarial panels (18 reproduced lint defects fixed), and a live A/B test on three real repos (all detection states executed unattended with zero data damage). Design principle: files + grep + `index.md` — no embeddings, no retrieval infra. The enforcement model is deliberately honest: structure guards check shape, write-forcing gates force *that* you write, and knowledge quality stays where it belongs — with the model and the contract.

## Explicit Commands and Hook Model

Enter these in the client prompt:

| Task | Claude Code | Codex |
| ---- | ----------- | ----- |
| Sync documents | `/syncing-docs` | `$syncing-docs` |
| Write a canonical handoff | `/handoff` | `$handoff` |
| Produce a fresh bundle | `/handoff-fresh` | `$handoff-fresh` |
| Resume from an artifact | `/pickup` | `$pickup` |
| Wrap up a session | `/wrap` | `$wrap` |
| Wrap up and request a fresh bundle | `/wrap --with-fresh` | `$wrap --with-fresh` |

These flows are manual by default. A client can select a skill from ordinary wording only when it is exposed for model invocation. See [hook guidance](HOOKS.md) for deprecated auto-handoff hooks.

The Claude Code entry point for the OKF skill is `/okf`.

### Research

| Skill | Version | Description |
|-------|---------|-------------|
| [study](.claude/skills/study/) | 1.2.0 | Structured web research with source verification and hypothesis tracking |

Standalone skill. No dependencies on other skills in this collection.

### Forge (Autonomous Workflows)

| Skill | Layer | Version | Description |
|-------|-------|---------|-------------|
| [forge-claude-teams](.claude/skills/forge-claude-teams/) | 0 (practices) | 1.1.0 | Claude Code best practices for Agent tool, TeamCreate, SendMessage |
| [forge-codex-multiagent](.claude/skills/forge-codex-multiagent/) | 0 (practices) | 1.2.0 | Codex CLI best practices — incl. role→prompt templates (#15250), 429 resilience, turn keep-alive |
| [forge-research](.claude/skills/forge-research/) | 1 (capability) | 1.2.0 | Autonomous multi-agent research with hypothesis tracking and adversarial challenge |
| [forge-builder](.claude/skills/forge-builder/) | 1 (capability) | 1.3.0 | Autonomous building/coding with self-review, self-improvement, and quality gates |
| [forge-orchestrator](.claude/skills/forge-orchestrator/) | 2 (orchestrator) | 1.5.0 | Milestone-gated cycles with hook-enforced gates, OKF artifact layer, and compound learning |

Layered architecture with custom agents for execution isolation:

```
forge-orchestrator (Layer 2)
  ├── forge-research (Layer 1) ──→ forge-claude-teams OR forge-codex-multiagent (Layer 0)
  ├── forge-builder (Layer 1) ──→ forge-claude-teams OR forge-codex-multiagent (Layer 0)
  └── Custom Agents: forge-adversarial-reviewer, forge-build-worker,
                     forge-research-worker, forge-performance-auditor
```

Use `/forge [goal]` to launch the orchestrator, or invoke Layer 1 skills standalone with `/forge-research [topic]` or `/forge-builder [task]`. See [AGENTS.md](AGENTS.md) for the full dependency graph and custom agent details.

The orchestrator's terminal gates are **hook-enforced** (`forge_completion_guard.py` blocks evidence-free completion; `forge_spawn_breaker.py` enforces the circuit limits) and its artifact tree is organized with an **OKF-lite layer** (`okf_bundle.py`). [forge-skillopt/](forge-skillopt/) is an optional, evidence-gated pilot for optimizing the orchestrator prose with [SkillOpt](https://github.com/microsoft/SkillOpt) against a deterministic reward over real forge runs — the gradable substrate (reward scorer, security gate, noise gate) is built and tested; the optimization run is budget-gated.

## Why These Exist

Claude Code sessions are stateless — context is lost on `/clear` or crash. After enough sessions where I had to re-explain project state from scratch, I built these skills to fix three things:

- `handoff` captures what was done, what failed, and what's next. A new session reads HANDOFF.md and picks up where the last one left off.
- `syncing-docs` detects when code changes make docs stale and fixes them. No more outdated README sections or wrong file paths in CLAUDE.md.
- The meta-tooling skills (`creating-skills`, `updating-skills`, `auditing-skills`, `testing-skills`) enforce consistency so skills don't degrade as you iterate on them.

## Dependencies

### Between skills in this collection

```
wrap ──→ syncing-docs ──→ managing-doc-manifest
  │
  └──→ okf distill (repos with an okf wiki)
  └──→ handoff ───────────┐
  └──→ handoff-fresh ─────┤ (optional via --with-fresh)
                          │  writes artifacts
                          ▼
              pickup (consumer) ◀── explicit client skill entry
              reads HANDOFF.md / .handoff-fresh bundle / FORGE-* ,
              enforces full read + receipts, replays verbatim last
              exchange, runs verify-still-true gate

updating-skills ──→ creating-skills (spec rules)
                └──→ auditing-skills (validation checklist)
                └──→ testing-skills (run evaluations)

testing-skills ──→ creating-skills (EVALUATIONS.md format)

study (standalone)

forge-orchestrator ──→ forge-research (research phase)
                   └──→ forge-builder (build phase)
                   └──→ forge-claude-teams OR forge-codex-multiagent (platform practices)
                   └──→ forge-adversarial-reviewer, forge-build-worker,
                        forge-research-worker, forge-performance-auditor (custom agents)

forge-research ──→ forge-claude-teams OR forge-codex-multiagent (platform practices)
               └──→ study (optional, fallback to direct WebSearch)
               └──→ forge-adversarial-reviewer (optional, for adversarial challenge)

forge-builder ──→ forge-claude-teams OR forge-codex-multiagent (platform practices)
```

A full wrap requires dependencies the active client can invoke. Check the model-visible catalog even when the files are installed or a user command is visible. Wrap reports unavailable or failed stages and continues with independent ones. When the requested fresh producer can run, it follows its own prerequisite checks. Wrap passes `--no-sync` only after successful docs sync. If the fresh producer is unavailable or validation fails, the report can point to a still-valid canonical handoff. `--no-handoff` runs docs stages only and conflicts with `--with-fresh`.

### External dependencies

| Dependency | Required by | Type | How to get it |
|------------|-------------|------|---------------|
| [claude-md-improver](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/claude-md-management/README.md) | Wrap instruction-doc quality | Anthropic official plugin | Claude Code `claude-md-management` plugin, or an enabled skill entry in the active client |

### Optional integrations

- `syncing-docs` checks for an `architect/` directory (created by [forging-plans](https://github.com/gradigit/forging-workflow)). If it doesn't exist, this is silently skipped.
- `handoff` references CLAUDE.md, AGENTS.md, TODO.md, and `architect/` files if present. None are required.
- `handoff` and `handoff-fresh` default to `--ignore-mode local`, which writes `HANDOFF.md` and `.handoff-fresh/` into `.git/info/exclude` (local-only ignore). Use `--ignore-mode shared` to write ignore entries to `.gitignore`, or `--ignore-mode off` to disable.
- `handoff-fresh` emits a fresh-agent bundle at `.handoff-fresh/current/` by default: `claude.md`, `agents.md`, `todo.md`, `handoff.md`, `context.md`, `reports.md`, `artifacts.md`, `state.md`, `prior-plans.md`, `read-receipt.md`, `session-log-digest.md`, `session-log-chunk.md`, `handoff-everything.md`, and `index.md`. It also updates root `HANDOFF.md` as a bridge pointer to bundle handoff, supports an agent-internal `--validate-read-gate` preflight check before coding, enforces shared-context parity between bundle `claude.md` and `agents.md`, and keeps log continuity token-budgeted.

## Customization

These skills are workflow opinions. They assume:
- Projects should have CLAUDE.md and AGENTS.md for persistent cross-agent context
- Sessions should end with a handoff for continuity
- Documentation should be tracked with `.doc-manifest.yaml`
- Skills should follow the [Agent Skills spec](https://agentskills.io)

You're free to modify any of these to fit your workflow. The skills are MIT-licensed.

### Common customizations

- Don't want `.doc-manifest.yaml`? Remove `managing-doc-manifest` and the manifest step from `syncing-docs`
- Don't use HANDOFF.md? Use `syncing-docs` standalone without `wrap` or `handoff`
- Want a different HANDOFF.md format? Edit `handoff/templates.md`
- Want different audit rules? Edit `auditing-skills/checklist.md`

## Maintaining this repo

The maintainer's `~/.claude/skills` entries for these skills are symlinks into this repo, so edits
here are live. To publish a new skill:

1. Build and test it in `~/.claude/skills/<name>/`.
2. Copy it into `.claude/skills/<name>/` in this repo.
3. Add a row for it to the matching table under [Skills](#skills).
4. Replace `~/.claude/skills/<name>` with a symlink to the repo copy.
5. Commit and push.

## Related

- [forging-workflow](https://github.com/gradigit/forging-workflow) — Companion repo for turning rough ideas into implementation-ready prompts and plans
- [Anthropic Skills](https://github.com/anthropics/skills) — Official skills from Anthropic
- [Agent Skills Spec](https://agentskills.io) — The open standard these skills follow
- [Claude Code Docs: Skills](https://code.claude.com/docs/en/skills) — Official documentation

## License

MIT — see [LICENSE](LICENSE).
