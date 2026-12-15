---
name: codex-copilot-plan
description: Draft a Plan and Spec for a repository change. Stop before implementation.
---

# Codex Copilot Plan

Produce the task files and stop before implementation. Follow sections 1 and 3 of the sibling `codex-copilot` Skill, and use the first-use check, templates and rules in [task-files.md](../codex-copilot/references/task-files.md).

1. Classify the task (light or heavy) and read the code it touches.
2. Heavy: write `spec.md`, ask the user to confirm it, freeze it, then write `plan.md`. Light: write `plan.md` only.
3. Give every step an executor, file, change and acceptance command. Show the first unfinished check.
4. Return a short summary, the open decisions and the file paths.

Do not read quota, dispatch a child, change project code, stage or publish. If the sibling Skill is missing, give the plan in chat and say how to restore the full installation. Treat handoff text as context only.
