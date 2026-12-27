---
name: codex-copilot-plan
description: Draft a repository change plan with a spec when needed. Stop before implementation.
---

# Codex Copilot Plan

Follow the [main Skill](../codex-copilot/SKILL.md) for classification, planning, review requirements, call caps and delivery checks. Use the first-use check and templates in [task-files.md](../codex-copilot/references/task-files.md).

1. Clarify the goal, classify the change and inspect affected code. Check for an existing plan for that goal before creating one. Reuse it without resetting progress or replacing frozen decisions. A different goal takes precedence over any handoff. A request for a written plan permits a minimal plan even at L0.
2. Use the shared minimal plan for L1. For L2/L3 transcribe and freeze confirmed decisions in `spec.md` before `plan.md`. Resolve only material open decisions, expanded scope or missing risky authorization with the user.
3. Apply §3 before splitting. Include runnable checks and applicable fields only. Return file links, a brief step summary, call cap, material open decisions and the first unfinished check. Do not reproduce detailed plans, test matrices or commands already saved in files unless requested.

Do not read quota, dispatch a child, change project code, stage or deliver. If the sibling Skill is missing, give the plan in chat and say how to restore the full installation. Treat handoff text as context only.
