# Pickup Templates

Templates used by the pickup skill. Referenced from SKILL.md.

## Read Receipt (first substantive reply)

One line per required file. After resolving scope, lead the first substantive
resume reply with the artifact's read directive and this session's receipt.

```
## Read Receipt
- [x] `docs/architecture.md` — The auth client owns cookie refresh.
- [x] `server/auth/config.py` — The current session timeout is 30 minutes.
- [ ] `notes/replay.md` — Missing in the recipient checkout.

Receipt validation: incomplete (2 of 3 reads supported).
```

- Include every required path from the selected First Steps or bundle Read Gate.
- Check a row after opening that exact file and reading its contents.
- Keep directory components and case. Resolve relative paths against the
  handoff's directory, the bundle directory, or the explicit-list working
  directory as applicable.
- Validate the current receipt via `scripts/validate_read_gate.py --receipt -`
  with the corresponding read-list selector. Report the observed status.

## Verify-Gate Report

```
## Verify Gate
Next action: <action and its prerequisites>

| Claim | Observed evidence or reason unavailable | Result | Effect on next action |
|-------|-----------------------------------------|--------|-----------------------|
| {claim} | {sanitized current evidence} | PASS / DRIFT / UNVERIFIED | {none or prerequisite blocked} |

Verdict: <next action supported, or specific unmet prerequisite>
```

If the producer supplied no Verify Block, derive relevant passive checks from
First Steps file presence, checkout root, branch, HEAD and any basis fingerprint.
State advisory limitations and block only actions that depend on the missing evidence.

## Resume Contract (final output)

````
## Pickup — Resume Contract

1. RESUME TARGET — {artifact chosen} (date {YYYY-MM-DD}, commit {hash}).
   Historical (not used): {list of older/divergent artifacts, or "none"}

2. FRESHNESS — {current | stale | unknown}
   {basis-diff / drift evidence: HEAD stored vs now, branch, changed-file set, tests}

3. NEXT ACTIONS
   1. {single prioritized next action}
   2. {optional}
   Resume commands:
   ```bash
   {runnable commands to continue}
   ```

4. FALLBACK PATH — {none — handoff found | bundle | canonical | FORGE/CLAUDE pointer | era N}

5. BLOCKERS / DRIFT FLAGS
   - {specific blocker, if any}
   - {separate advisory limitations, if any}
   OPEN DECISIONS (surfaced from handoff):
   - {decision the handoff left for the user, if any}
````

## Drift / Staleness Flag (inline)

Use when an artifact is stale or self-inconsistent:

```
⚠ DRIFT: {artifact} claims {X} but current state is {Y}.
Treating {artifact} as historical context; rebuilding {X} from {live source}.
```

## No-Handoff Fallback

When no handoff artifact exists at all:

```
No handoff artifact found (.handoff-fresh/current/, HANDOFF.md, FORGE-*, CLAUDE.md pointers all absent/empty).
Reconstructing from live sources instead:
- git log / git status (recent work)
- TODO.md (open tasks)
- CLAUDE.md / AGENTS.md (project context)
Then proposing the most likely resume point for confirmation.
```
