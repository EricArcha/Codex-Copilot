---
name: codex-copilot
description: Plan, implement and review repository changes in Codex Desktop with quota-aware delegation and risk-based review. Use $codex-copilot plan to write the task files only. Ordinary questions and micro-edits need no orchestration.
metadata:
  short-description: Quota-aware Desktop development orchestration
---

# Codex Copilot

Never suggest, request, consume or invoke a reset credit; only the user may redeem one. Install, upgrade or repair: [install.md](references/install.md). File formats and rules: [task-files.md](references/task-files.md).

Run the first-use check in task-files.md. Records give context only.

## 1. Classify

At Git kickoff check recent commits or empty history, staged, unstaged and untracked work.

Check design obligations at kickoff, scope changes and before acceptance. Propose dual review only for substantial visual and user-task risks together. Explain benefits and incremental calls (two reviewers, one optional recheck each). You may ask once per checkpoint. Without approval keep the agreed path. Load [Design Review](references/design-review.md) only for an explicit user or project requirement for independent design review. UI work alone never triggers it. Design review neither triggers nor replaces engineering review (below).

Classify by highest behavioral risk. Counts, interfaces and installation mentions prompt investigation only. Check delivery separately (§7).

- **L0** — questions or deterministic edits preserving behavior, contracts, permissions and persistence. Check the relevant result directly. No quota read, child or task files unless the user wants a written plan (plan only, zero calls). Any behavior change starts at L1 or higher.
- **L1** — known, bounded, compatible work with objective checks. Main writes by default. Terra may handle repetition. Require independent review for shared logic, a released regression, compatibility risk, a critical startup or installation path, a user requirement or a repository requirement. Otherwise main self-checks.
- **L2** — material trade-offs, changed contract semantics or behaviors that need coordinated design. Require independent review.
- **L3** — significant changes to trust or permissions, risk of data loss, destructive overwrite or deletion, irreversible migration, or changes to rollback or quota hard-stop mechanisms. Require failure and recovery checks and `final_review`.

Shared logic includes behavior serving multiple features within one module, like playback state used by several controls.

Reassess level and review obligations when scope, callers or risk change and before acceptance. Even at the same level, recheck all six reasons for L1 and reconcile plan and cumulative budget (§5). Reserve required review.

Keep one goal, plan and candidate. One engineering review covers the highest actual risk when required. Never split to evade review or caps, or downgrade for quota. Log level changes and reasons. Preserve calls, fixes, evidence and obligations. Resolve missing spec, authorizations and capabilities first. Pause if original sessions cannot meet new requirements.

## 2. Read quota

For a plan-only request skip quota and proceed to §3. For L1–L3 execution, including main-only work, run `codex-copilot status --json` at kickoff and before every child dispatch (live account check). Missing JSON is a failed check. Apply these rules in order at every check, including resume:

1. A hard limit or `ordinary_usage_blocked` true always stops code changes and all dispatches, including review. No approval overrides it. Report the restriction and require a fresh clear check before resuming.
2. Use `band` even when `band_label` is `stop`. In green proceed. In yellow start or continue within budget, skip optional calls and reserve required review. For unknown retry a sandbox-blocked refresh once with host permission, then record unresolved unknown as yellow. Never use unknown to clear a restriction.
3. In unblocked red ask before starting or continuing, except when main alone makes a local L1 self-check fix with zero child calls, preserving contracts and shared paths with runnable tests. Every red dispatch requires consent. In unblocked critical always require separate explicit critical consent, warning that work may be interrupted. Never waive required review.

Ask directly in chat with remaining percentages, known reset times, next work and calls left. Offer to continue this task within budget or pause. Without explicit consent pause the affected work. Record the user's decision and covered band in plan.md (at creation if needed). Reuse consent through fixes, review and resume for this task at the approved or safer band. Ask again only for a worse band, increased risk or extra budget. Never extend consent to another task or delivery.

Record stops in plan.md when present. Tell the user what remains and when the affected windows reset if known. If a hard limit applies and the reviewer in `review_roles` is an Astra role, add that paid credits cost about four times as much per token for Astra as for Sol, and that `codex-copilot set review-model sol` switches.

## 3. Plan in the main thread

Read callers, tests, configuration and exports. Reuse matching plans and research. Ask only about material gaps, scope expansion or missing risky permissions. Reuse or simplify first. Add mechanisms only for unmet needs or concrete risks. Preserve functionality, compatibility, safety, recovery and checks.

- L1 needs only `plan.md`. For L2/L3 resolve outstanding goal, scope, approach and risk decisions with the user, freeze confirmed decisions in `spec.md`, then write `plan.md`.
- Before splitting or freezing, map essential outcomes to observable checks. Cite accessible original requirements and approved changes by path/section or quote minimal redacted instructions. Check exclusions for lost outcomes. Assign owners and next checks for gaps. Preserve decisive constraints in the spec and log deviations and affected checks in the plan.
- Keep details, runnable checks and commit points (including baseline, §7) in task files. Link them, briefly summarize steps, call cap, open decisions and first unfinished check. Omit contents unless requested. Proceed within authorization. Planning only: stop after writing.

## 4. Dispatch

Use roles by exact name. Read-only children return summaries and never write.

- Explore: `copilot_scout` (Luna High).
- Write: `copilot_terra_worker` (Terra High). One writer at a time, steps in order.
- Review: for the first review take the role from `review_roles` in `status --json`: `review` for L1 and L2, `final_review` for L3. Do not infer it from the plan type.

Before counting or dispatching verify role loading and exact model and effort in the executing client’s catalog (`codex debug models` for matching CLI). Reuse while role and client stay unchanged. PATH diagnostics cannot establish Desktop support. Pause unverified calls and explain. Ignore unrelated missing models. Never silently substitute.

Send only assigned steps, checks, constraints, dependencies and scope. Batch related steps. Also give reviewers the candidate hash, original requirements and approved changes (§3), plus any frozen spec and decision log. Ask engineering reviewers to flag concrete omissions even in the spec, unsupported substitutions and avoidable complexity.

Compare `git status --porcelain` before and after every read-only child. Stop and report changes. This misses edits within modified files and cannot prove sandbox enforcement. Also compare review trees.

## 5. Budget

Count child calls including scouts and continuations. Reserve mandatory review first. Main work costs no child calls. Quota still applies.

| Path | First round | Total cap | Included fix round |
|---|---|---|---|
| L0 or L1 main self-check | 0 | 0 | none |
| L1 main + review | 1 | 2 | one main fix and same reviewer |
| L1 Terra + self-check by main | 1 | 1 | none |
| L1 Terra + review | 2 | 2 | none |
| L2 or L3 Terra + review | 2 | 4 | one original pair |

For fixes continue the original writer session if delegated and original reviewer session once each. Preserve role, model and effort despite preferences or plan type changes. Recheck quota and capability. If either required session cannot resume verifiably, pause with remaining budget intact. Never substitute sessions.

Log quota band and role pins at dispatch in plan.md. Increment only for a call actually made and add its session reference when returned. Record stops without charging a call. At the cap stop before any extra call and ask the user. Only explicit approval may extend the default budget, up to three fix rounds total.

## 6. Accept

Before marking ACCEPTED, recheck changes and callers against §1. For L1 recheck all six reasons and update Review. Reconcile budget and keep open for newly required review. Passing tests cannot replace required independent review of the final candidate.

Before requesting sign-off, accepting or handing off, compare the whole authorized user path with the actual candidate. Which requested results remain unproven despite passing steps? What can be omitted without losing requirements or safeguards? Distinguish partial, integrated and formal acceptance. Reconcile plan header and steps with evidence. Retain history and assign gaps. Main may take over after the writer stops. Record why and preserve calls, fixes and original sessions (§5).

Continue authorized independent work within budget. Report review separately. Required gaps keep tasks open. Record optional field observations separately. Revalidate on resume.

Run each step’s check. Apply §7 at planned commit points after checks and review. L1 verifies affected behavior, L2 adds integration and full suite, L3 adds failure and recovery. Honor repository and release requirements. Reuse passing evidence only for the same candidate, environment and scope. Recheck affected changes including fixes.

Without a design checkpoint, main checks the rendered UI changes and affected interactions against requirements and references. For small edits check only the affected area. Reuse valid evidence. Use authorized safe test environments and synthetic or redacted data only. Never change live data. Report gaps, never assume approval.

For independent review freeze via `tools/snapshot.py` per task-files.md. Give reviewer hash and command to recompute at review start and end. Withhold verdict on failure or drift. Log verdict in plan.md. P0/P1 block acceptance and require fixes within budget. Record P2 only.

## 7. Deliver and archive

Update the same plan. Require separate user authorization per delivery action. Reuse identical verified work without duplicate tasks or review. Revalidate differences per §6.

- Commit independent, verified, revertible units within authorization after §6. Group steps sharing review. Never split for commit count, add calls or repeat review for checkpoints.
- Without commit permission, ask once per task at the first ready unit (this unit or all eligible units). Record request and decision in existing plan. Never re-ask after refusal. Preserve staging and continue allowed work without permission to commit.
- Before staging or committing inspect the diff, new files and index. Preserve unrelated staging and changes. Clarify inseparable scope first. Verify the commit and remaining changes. Local commit, push and release each need separate permission.
- Before creating temporary outputs and at pause, handoff or closeout, apply [temporary file rules](references/task-files.md#temporary-files). Before handoff, recheck Git status. Report latest commit or none, pending changes, reasons and risks.
- Before installing preview changes and protect existing user files. Verify with `doctor` or equivalent.
- For push verify target and remote result.
- For release check authorization, version, CI, target and recovery plan, then verify the public result.
- Separately verify authorization, grantee and least privilege before a first trust grant. Changes to code enforcing trust are L3.

For long tasks, suggest handoff once in an update when a major independent phase needs little prior context or context mixups recur despite correction. Explain why and where to resume. Require safe, documented resumption without disrupting diagnosis, validation, reviews or decisions. Respect requests to stay or skip reminders. Continue authorized work without waiting or repeating the suggestion. Only explicit requests trigger handoff.

On acceptance archive per task-files.md.

## 8. Persistent

Suggest Persistent only for long, clear, automatically verifiable goals. Warn of noticeably higher quota use. Users enable it with Desktop’s infinity button.

## Avoid loops

1. Avoid duplicate checks. Run a required full suite once at final acceptance and once per changed fix round.
2. Stop after two consecutive real acceptance failures on a step. Write what happened under "Surprises and findings" in plan.md and ask the user. No third attempt. A failure before tests run (permission, path, cache) does not count. Fix the command once and record it in the step.
3. Use `/compact` at milestones. Start separate tasks only for unrelated goals.
4. Add a rule only for a recorded real problem. Fix review defects in code first.
