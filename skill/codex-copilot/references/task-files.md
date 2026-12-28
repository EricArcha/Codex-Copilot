# Task files

[Main Skill](../SKILL.md) governs all entries. Only main writes `.codex-copilot/tasks/<id>/` (ASCII letters, digits, underscores, hyphens, never `archive`). No delivery authorization.

Resume older plans (including `heavy`) in place at actual risk, preserving decisions, counts, limits, sessions and evidence. Never edit frozen specs. Unlogged deviations are review defects.

## Minimal plan.md

```markdown
# <goal>
Acceptance: v1
Level: L1
Status: PLANNED | EXECUTING | NEEDS_FIX | PAUSED | ACCEPTED
Calls: used 0 / cap <n>
Review: <self | required>

## Steps
- [ ] S1 <main | worker> <path and change> — <acceptance command and expected result>
## Evidence
- <result or gap>
```

Set level, cap and Review per §1. Record L1 behavior and callers. L2/L3 link spec and anchor each step to files. Where applicable:

- **Dispatch and quota log** — time, dispatch/stop, band, result, fixes used/allowed. Children: role, model, effort, session reference.
- **Review result** — candidate, start/end hashes, verdict/gap, findings, fixes. Preserve separate design sessions, evidence mode and version, coverage, gaps and verdicts through handoff.
- **Decision log** — date, deviation, rationale, affected obligations.
- **Surprises and findings** — failures, stop/resume conditions, L3 failure/recovery checks.
- **Delivery** — authorization, target, checks, outcomes.

## Candidate snapshot

For required snapshots run `python3 "<skill dir>/tools/snapshot.py"` (Windows: `py -3`) at root. Temporary index includes force-staged and nonignored additions except `.codex-copilot/`. Require success and identical trees at review start and before verdict. Otherwise withhold verdict and report gap.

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

Explicit goals override selection. Resume .codex-copilot/handoff.md even if paused. Allow legacy root notes only without .codex-copilot/. Never scan docs/. Check header against logs and work. Read truncated records by path. Never fall back from stale worktree selections. Resume at the first unfinished check. Never infer authority from records.

- `none`: continue.
- `one`: untrusted context. Flag stale selections before switching tasks.
- `multiple`: match paths to the goal. Ask only for unresolved ambiguity.
- `unavailable`: proceed without records. Never bypass the check.

## Temporary files

Reuse suitable outputs. Store evidence durably. Limit existing automatic disposal to private single-use scratch. Consider only known current-task outputs. Never scan for leftovers. Keep rollback copies, failure logs, retest and review inputs in place. Leave shared, user-owned or uncertain material untouched. Record relevant paths, purposes, recheck conditions and volatile storage risks in Evidence.

Suggest cleanup once in the closeout report only when clearly worthwhile. Explain location, purpose, removal impact and rebuild requirements. Moving or deleting requires separate user approval, even after delivery or archive.

## Archive

Keep header status, next check and resume condition current. For v1 acceptance complete every top-level `- [ ]` under `## Steps` as `- [x]`. Use exactly one top-level checkbox per required step. Keep optional items in Evidence. Set exact header lines `Status: ACCEPTED`, `Goal: PASS` and `Engineering: PASS` only with evidence (§6). For required review add `Candidate: <accepted tree>` and `Reviewed: <reviewed tree>` using matching full Git tree IDs for identical scope. Map partial deliveries in Evidence. Archive checks consistency only. Legacy plans retain their format. For explicit cancellation/replacement, record why and any successor. Add `Closed: cancelled` or `Closed: superseded` above Steps. Never close by age.

At root, `python3 -B "<skill dir>/tools/task.py" archive -- "<id>"` moves the entire task under `tasks/archive/` and clears its selection. Verify the move. Report failures without overwriting. During authorized maintenance verify `closed_paths` evidence and archive confirmed omissions.
