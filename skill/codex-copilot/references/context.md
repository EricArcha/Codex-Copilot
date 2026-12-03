# Context and checkpoint policy

Keep one primary thread per coherent, reviewable outcome rather than per project.

## Plan and Spec

For planning only, read the applicable repository instructions, existing plans and
specs, and the smallest useful code scope. The current agent drafts the Plan + Spec
before any doctor check, quota read, run creation or dispatch. Deliver in chat by
default. If the user requests a file, use the existing project documents where
applicable. Limit edits to the requested planning documents and stop after delivery.

- **Spec:** Target behavior, scope, relevant failure cases and observable acceptance.
- **Plan:** First independently verifiable delivery, implementation order, dependencies,
  unresolved decisions and recovery where relevant.

For implementation authorized later, carry forward the selected version and first
delivery. Recheck the scope against the current repository and classify by risk.
Heavy work requires the usual independent planner, bound planning evidence and write
authorization. The planner checks the existing draft and updates stale or missing
parts.

## Resume a long task

At kickoff, keep the first delivery and its acceptance condition in the existing
Plan + Spec or checkpoint. On every resume, including after compaction, recover
that delivery and compare its first unfinished acceptance condition with the
current code and evidence. Take the next authorized step that advances it or
resolves a specific prerequisite. During research, gather the evidence needed
for the current decision and move on when the decision is supported.

If blocked, record the blocker, recovery already attempted and the event or
evidence that would allow resumption. For an unchanged blocker, make at most one
bounded recovery attempt when authorized. If the next step depends on approval,
quota or external access, wait for the relevant change. Advance another delivery
only if it is already authorized, listed in the plan or checkpoint, and
independently verifiable without that blocker. Keep the original delivery in the
checkpoint. If no such work is ready, stop the current work and avoid repeating
the same check on the next automatic resume. When the blocker clears, return to
the original delivery's next unfinished acceptance condition and keep the
existing run's constraints.

## Checkpoints

After planning, retain the goal, constraints, affected modules, risks, and definition of done. Do not copy raw exploration into the primary thread.

After implementation, retain changed files, decisions, verification commands and results, open findings, and remaining risks. Ask for `/compact` after a tool-heavy milestone when the client has not already compacted the task.

Fork only when exploring a genuinely different direction; a fork preserves history and is not a substitute for a clean handoff.

When pausing or starting a new task, return this checkpoint:

```markdown
## Goal
## Current state
## Decisions
## Changed files
## Verification
## Known risks
## Blocker, recovery attempted, and condition to resume
## Next action
```

Reference existing plans, diffs, ADRs, or commits instead of duplicating them. Redact secrets and personal data.
