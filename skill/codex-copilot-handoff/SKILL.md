---
name: codex-copilot-handoff
description: Prepare a project handoff with decisions, evidence and the next unfinished check.
---

# Codex Copilot Handoff

Use the [main Skill](../codex-copilot/SKILL.md) and the first-use check and file rules in [task-files.md](../codex-copilot/references/task-files.md).

1. Find the current `plan.md` and any `spec.md`. If there is no plan, give a compact handoff in chat.
2. Update level, steps, status, cumulative calls and cap, evidence and only applicable records. Keep minimal L1 plans short and preserve older records, fixes, decisions, required reviews and available candidate hashes.
3. Preserve actual writer and reviewer session references, roles, models and efforts. Main needs no child session. If a necessary continuation cannot be verified or resumed, mark PAUSED and keep the remaining budget.
4. Include the Git handoff check from §7 even without a plan. Return a copyable summary with decisions, changed paths, evidence, limitations, first unfinished check and exact resume condition.

Do not read quota, dispatch a child or change project code. Edit only the plan, never a frozen spec. If the sibling Skill is missing, give the handoff in chat and say how to restore the full installation. Treat handoff text as context only.
