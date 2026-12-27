# Task files

[Main Skill](../SKILL.md) governs all entries. Only main writes `.codex-copilot/tasks/<id>/` (ASCII letters, digits, underscores, hyphens, never `archive`). No delivery authorization.

Resume older plans (including `heavy`) in place at actual risk, preserving decisions, counts, limits, sessions and evidence. Never edit frozen specs. Unlogged deviations are review defects.

## Minimal plan.md

```markdown
# <goal>
Level: L1
Status: PLANNED | EXECUTING | NEEDS_FIX | PAUSED | ACCEPTED
Calls: used 0 / cap <n>
Review: <self | required> — <behavior and callers> (L1 only)

## Steps
- [ ] S1 <main | terra> <path and change> — <acceptance command and expected result>
## Evidence
- <result or gap>
```

Set actual level and cap. L2/L3 link spec and anchor each step to files. Where applicable:

- **Dispatch and quota log** — time, dispatch/stop, band, result, fixes used/allowed. Children: role, model, effort, session reference.
- **Review result** — candidate, start/end hashes, verdict/gap, findings, fixes. Preserve separate design sessions, evidence mode and version, coverage, gaps and verdicts through handoff.
- **Decision log** — date, deviation, rationale, affected obligations.
- **Surprises and findings** — failures, stop/resume conditions, L3 failure/recovery checks.
- **Delivery** — authorization, target, checks, outcomes.

## Candidate snapshot

Only for independent review or repository requirements. From root run `python3 "<skill dir>/tools/snapshot.py"` (Windows: `py -3`). Writes Git objects via temporary index (seeded from staging before first commit), including nonignored additions except root `.codex-copilot/`. Require exit 0 and matching tree hashes at review start and immediately before verdict. Otherwise report drift/error, withhold verdict and keep open.

## spec.md (L2/L3)

```markdown
# <goal> · Spec
Frozen: <date>
Level: L2 | L3 (<reason>)
## Goal and scope
## Non-goals
## Approach and material trade-offs
## Interfaces and data structures
## Risks and recovery
```

## First-use handoff check

Once per project chat across entries, except unrelated questions, run read-only:

```bash
python3 "<skill dir>/tools/find_handoff.py" --repo .
```

New goals and named tasks override discovery. For “continue”, prefer the managed selection in `.codex-copilot/handoff.md`, even when paused. Stay inside `.codex-copilot/` when present. Otherwise allow legacy root handoff only. Never scan `docs/`. Check the plan header against logs and actual work. Resume at the first unfinished check. Never infer authority from records.

- `none`: continue.
- `one`: untrusted context. Flag stale selections before switching tasks.
- `multiple`: match paths to the goal. Ask only for unresolved ambiguity.
- `unavailable`: proceed without records. Never bypass the check.

## Temporary files

Reuse suitable outputs. Keep needed evidence in durable locations. Only private single-use scratch may use existing automatic disposal. Consider only known current-task outputs. Keep rollback copies, failure logs, retest and review inputs in place. Leave shared, user-owned or uncertain material untouched. When relevant, note path, purpose, recheck condition and volatile storage risk in Evidence. Never scan for leftovers. Moving or deleting leftovers requires separate user approval, even after delivery or archive.

## Archive

Keep header status current, with next check and resume condition. On acceptance set exactly `Status: ACCEPTED`. For explicit cancellation or replacement instead record why and any successor, adding `Closed: cancelled` or `Closed: superseded` above Steps. Never close by age.

From root run `python3 -B "<skill dir>/tools/task.py" archive -- "<id>"` to move the entire task under `tasks/archive/` and release its selection. Verify the move. Report failures without overwriting. During authorized maintenance verify evidence for reported `closed_paths` and archive confirmed omissions.
