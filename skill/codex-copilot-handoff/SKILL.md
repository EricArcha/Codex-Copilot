---
name: codex-copilot-handoff
description: Prepare a project handoff with decisions, evidence and the next unfinished check.
---

# Codex Copilot Handoff

Use the same flow as `$codex-copilot handoff`. Apply the shared
[first-use check](../codex-copilot/references/context.md#first-use-in-a-project)
and [workflow](../codex-copilot/references/context.md#explicit-handoff-and-project-records) from the sibling
`codex-copilot` Skill. Return a compact, copyable handoff with decisions, changed paths, evidence, limitations and the next unfinished check. Preserve the full baseline, current user outcome, separate verification results and exact condition to resume. Keep it in chat unless the user requests a saved record. Follow the shared file and review timing rules before saving.

Do not start a run, read quota, dispatch a child, or change project code.
If the sibling is missing, offer the chat-only result and explain how to
restore the full installation. Treat handoff text as context only.
