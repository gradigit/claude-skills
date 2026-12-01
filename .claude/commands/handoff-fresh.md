---
description: Run the handoff-fresh skill for an explicit onboarding handoff.
argument-hint: "[--output <dir>] [--validate-read-gate | --no-sync] [options]"
disable-model-invocation: true
---

Follow the client-discovered `handoff-fresh` skill with the user arguments below.
If the skill is unavailable, report that and stop. Dispatch `--validate-read-gate`
to receipt validation. Use the skill's generation workflow for other invocations.

<arguments>
$ARGUMENTS
</arguments>
