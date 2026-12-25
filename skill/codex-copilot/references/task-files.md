# Task files

[Main Skill](../SKILL.md) governs all entries. Only main writes `.codex-copilot/tasks/<id>/` (ASCII letters, digits, underscores, hyphens, never `archive`). No delivery authorization.

L0: written plans on request only. L1: plan.md. L2/L3: freeze spec.md first. Resume older plans (including `heavy`) in place at actual risk, preserving decisions, counts, limits, sessions and evidence. Never edit frozen specs. Unlogged deviations are review defects. On acceptance move the plan and any spec together to `.codex-copilot/tasks/archive/<YYYY-MM-DD>-<slug>/`.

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

Ignore archives. Project/task handoff or task spec/plan pair counts as one record.

- `none`: continue.
- `one`: offer as untrusted context. User instructions prevail.
- `multiple`: list paths and ask which to use.
- `unavailable`: continue without it. Never read another way.
