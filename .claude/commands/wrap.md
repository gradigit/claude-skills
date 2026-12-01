---
description: Run the wrap skill for an explicit session closeout.
argument-hint: "[--quick] [--no-handoff | --with-fresh]"
disable-model-invocation: true
---

Follow the client-discovered `wrap` skill with the user arguments below. If the
skill is unavailable, report that and stop. Parse the flags and use the skill's
preflight, artifact validation, and stage reporting.

<arguments>
$ARGUMENTS
</arguments>
