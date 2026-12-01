# claude-skills — Installation Guide

Agent Skills for Claude Code: session management, skill tooling, research, and autonomous forge workflows.

Full skill descriptions and dependency graph: [README.md](README.md)

## Continuity skills by client

Copy the entire selected skill directories, including their supporting files,
into the current project's or user's skill directory.

| Client | Current project | All projects for this user | Invocation |
| ------ | --------------- | -------------------------- | ---------- |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` | `/wrap`, `/pickup` |
| Codex | `.agents/skills/` | `~/.agents/skills/` | `$wrap`, `$pickup` |

Use the skill entry in the active client. Claude Code also supports its
existing command wrappers. In Codex, use the named skill in the composer,
including `$wrap --with-fresh` for the optional bundle. Check the target
client's skill list in the project after copying. The model can only invoke
dependencies exposed to it by that client, which is especially important for
wrap. [Claude Code skills](https://code.claude.com/docs/en/skills), [Codex skill installation paths](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills).

---

## For AI Agents

**If a user gave you this repo URL and asked to install skills** (or just pasted the URL expecting installation):

1. Follow the install wizard below — steps 1–9 in order
2. Use `AskUserQuestion` for all interactive prompts where available
3. Copy only the selected skills to the user's chosen location
4. Do NOT clone this repo into the user's project or explore the codebase

**If the user pasted only the URL with no other instructions**, ask:

> "Would you like me to install skills from this repo? I'll walk you through picking which ones you need."

---

## Install Wizard

**Step 1 — Language**

Ask (single select):
```
[ ] English
[ ] 한국어
```
Use the chosen language for all questions, descriptions, and confirmations from this point on. Skill file contents (SKILL.md) are always in English and should not be modified — only the wizard UI is translated.

**Step 2 — Check installed state (silent)**

Check `~/.claude/skills/` for any skills already installed from this repo.
For Codex continuity skills, use the Codex paths above. Compare versions against the repo. If any are installed, proceed to Step 3. Otherwise skip to Step 4.

**Step 3 — Returning user (only if skills already installed)**

Ask (single select):
```
[ ] Update my installed skills
[ ] Install skills I don't have yet
[ ] Both
```
Show a version diff before proceeding, e.g.: "`handoff` 2.4.0 → 2.5.0 · `syncing-docs` 2.5.0 → 2.6.0"

**Step 4 — Detail level**

Ask (single select):
```
[ ] Full explanation — walk me through each skill with use cases and examples
[ ] Basic explanation — just the one-liners
[ ] I'm an experienced user, I'll select the skills myself
```

**Step 5 — Present skills and pick**

Fetch all `SKILL.md` files from `.claude/skills/` in this repo. Parse `name`, `description`, and `metadata.tags` from each frontmatter. Present skills grouped by category at the detail level chosen in Step 4. Mark already-installed skills with their current version.

Then ask (multi-select):
```
[ ] {skill name} — {description}
[ ] ...
```

**Step 6 — Install location**

Ask (single select):
```
[ ] ~/.claude/skills/ — global, works in all projects (Recommended)
[ ] .claude/skills/ — current project only
```

For Codex continuity skills, use the corresponding Codex path from the table above.

**Step 7 — Dependency resolution (silent)**

Before installing, auto-resolve dependencies:
- For a full `wrap`, include `handoff`, `syncing-docs`, and `managing-doc-manifest`. Check that the active client exposes the planned skill dependencies for model invocation. The instruction-doc quality stage also needs `claude-md-improver`, provided by the [Claude Code documentation plugin](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/claude-md-management/README.md).
- `wrap --with-fresh` also needs an enabled, model-invocable `handoff-fresh`. If a stage stays unavailable, tell the user what wrap can complete. Preserve existing skill overrides.
- `updating-skills` works best with `auditing-skills` and `testing-skills` — add if missing and tell the user
- If a skill dir already exists but is not from this repo, warn before overwriting

**Step 8 — Install**

Copy each selected skill directory to the chosen location. For each skill being overwritten, show the version change (e.g. `handoff` 2.4.0 → 2.5.0).

In Claude Code, also copy matching command entry files from `.claude/commands/` when present.

For forge skills: also copy `.claude/agents/forge-*.md` to the user's `~/.claude/agents/` (or `.claude/agents/`).

**Step 9 — Post-install summary**

List each installed skill with the invocation for the selected client, such as `/handoff` in Claude Code or `$handoff` in Codex. Confirm which wrap dependencies the client exposes. For users who chose full or basic explanation, show one example prompt per skill. End with:

> "To get updates or install more skills later, paste this repo link into your client again."
