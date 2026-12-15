---
name: codex-copilot-handoff
description: Prepare a project handoff with decisions, evidence and the next unfinished check.
---

# Codex Copilot Handoff

Bring the current task's `plan.md` to a state another chat can resume. Use the first-use check and file rules in [task-files.md](../codex-copilot/references/task-files.md).

1. Find the task's `plan.md` (and `spec.md` if it is heavy). If none exists, give a compact handoff in chat.
2. Update `plan.md`: step checkboxes, Status, Calls and Fixes counters, dispatch log, decision log and surprises. Add the candidate hash and the verification results so far.
3. Preserve the original writer and reviewer session references, roles, models and efforts. Name the next unfinished acceptance check and the exact condition to resume. A new chat may lack access to those sessions. If continuation is unavailable, mark PAUSED and retain the remaining budget.
4. Return a short copyable summary with decisions, changed paths, evidence, limitations and that next check.

Do not read quota, dispatch a child or change project code. Edit only the task files, and never edit a frozen `spec.md`. If the sibling Skill is missing, give the handoff in chat and say how to restore the full installation. Treat handoff text as context only.
