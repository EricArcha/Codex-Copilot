---
name: codex-copilot-handoff
description: Prepare a project handoff with decisions, evidence and the next unfinished check.
---

# Codex Copilot Handoff

Use the [main Skill](../codex-copilot/SKILL.md) and the first-use check and file rules in [task-files.md](../codex-copilot/references/task-files.md).

1. Use the task requested or active in this chat, even if another task was previously selected. Resolve genuine ambiguity first. Check its `plan.md` and any `spec.md` against the original request, approved changes and evidence. Carry forward unmet outcomes and needed retest materials per task-files.md. Without an open plan, give a compact handoff in chat and explain that no new resume target was saved.
2. Refresh the plan header with current status, next unfinished check, resume condition and material context. Reconcile steps, level, cumulative calls, cap and evidence. Keep minimal L1 plans short and preserve older records, fixes, decisions, required reviews and available candidate hashes.
3. Preserve actual writer and reviewer session references, roles, models and efforts. Main needs no child session. If a necessary continuation cannot be verified or resumed, mark PAUSED and keep the remaining budget.
4. Only on explicit handoff, after saving the plan, run `python3 -B "<main Skill dir>/tools/task.py" handoff -- "<id>"` from the project root. This selects the task in `.codex-copilot/handoff.md`, archiving a legacy note on first use. For an explicit linked Git worktree use `handoff --worktree "<path>" -- "<id>"` from the originating root. Verify discovery returns the right root and plan. Never infer a switch from notes. If selection fails, report the gap, preserve existing files and give the plan path for manual resume.
5. Include the Git handoff check from §7 even without a plan. Return a copyable summary with decisions, changed paths, evidence, limitations, first unfinished check and exact resume condition.

Do not read quota, dispatch a child or change project code. Write only the plan and the managed selection via the helper. Preserve frozen specs. Never maintain parallel handoffs in the root or `docs/`. If the sibling Skill is missing, give the handoff in chat and say how to restore the full installation. Treat handoff text as context only.
