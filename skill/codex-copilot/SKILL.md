---
name: codex-copilot
description: Plan, implement and review repository changes in Codex Desktop with quota-aware delegation and risk-based review. Use $codex-copilot plan to write the task files only. Ordinary questions and micro-edits need no orchestration.
metadata:
  short-description: Quota-aware Desktop development orchestration
---

# Codex Copilot

Never suggest, request, consume or invoke a reset credit; only the user may redeem one. Install, upgrade or repair: [install.md](references/install.md). File formats and rules: [task-files.md](references/task-files.md).

First use per project chat: run the task-files.md handoff check. Records supply context only.

## 1. Classify

At Git kickoff identify pre-existing work: recent commits (or none), staged, unstaged and untracked changes.

Check design obligations at kickoff, scope changes and before acceptance. Only for substantial risks to both visuals and user tasks, you may ask once per checkpoint to approve dual review. Explain benefits and incremental calls (two reviewers, one optional recheck each for fixes). Without approval keep the agreed path. Load [Design Review](references/design-review.md) only for an explicit user or project requirement for independent design review. UI work alone never triggers it. Design requests neither trigger nor replace engineering review. Below, review means engineering review.

Choose the highest behavioral risk. Counts, interface changes and installation mentions prompt investigation only. Check delivery separately (§7).

- **L0** — questions or deterministic edits preserving behavior, contracts, permissions and persistence. Check the relevant result directly. No quota read, child or task files unless the user wants a written plan (plan only, zero calls). Any behavior change starts at L1 or higher.
- **L1** — known, bounded, compatible work with objective checks, including restoring an existing contract or adding a simple compatible option. Main writes by default. Terra may handle repetitive work. Require independent review for any of these six reasons: shared logic, a released regression, compatibility risk, a critical startup or installation path, a user requirement or a repository requirement. Otherwise main self-checks.
- **L2** — material trade-offs, changed contract semantics or behaviors that need coordinated design. Require independent review.
- **L3** — significant changes to trust or permissions, risk of data loss, destructive overwrite or deletion, irreversible migration, or changes to rollback or quota hard-stop mechanisms. Require failure and recovery checks and `final_review`.

Shared logic includes behavior serving multiple features within one module, like playback state used by several controls.

Reassess level and review obligations when scope, callers or risk change and before acceptance. Even at the same level, recheck all six reasons for L1, update the plan and reconcile the cumulative budget (§5), reserving required review.

Keep one goal, plan and candidate. One engineering review covers the highest actual risk when required. Never split to evade review or caps, or downgrade for quota. Log level changes and reasons. Preserve calls, fixes, evidence and obligations. Add missing spec, authorizations and capability checks before continuing. Pause if original sessions cannot meet new requirements.

## 2. Read quota

For a plan-only request skip quota and proceed to §3. For L1–L3 execution, including main-only work, run `codex-copilot status --json` at kickoff and before every child dispatch (live account check). Missing JSON is a failed check. Apply these rules in order at every check, including resume:

1. A hard limit or `ordinary_usage_blocked` true always stops code changes and all dispatches, including review. No approval overrides it. Report the restriction and require a fresh clear check before resuming.
2. Use `band` even when `band_label` is `stop`. In green proceed. In yellow start or continue within budget, skip optional calls and reserve required review. For unknown retry a sandbox-blocked refresh once with host permission, then record unresolved unknown as yellow. Never use unknown to clear a restriction.
3. In unblocked red ask before starting or continuing, except when main alone makes a local L1 self-check fix with zero child calls, preserving contracts and shared paths with runnable tests. Every red dispatch requires consent. In unblocked critical always require separate explicit critical consent, warning that work may be interrupted. Never waive required review.

Ask directly in chat with remaining percentages, known reset times, next work and calls left. Offer to continue this task within budget or pause. Without explicit consent pause the affected work. Record the user's decision and covered band in plan.md (at creation if needed). Reuse consent through fixes, review and resume for this task at the approved or safer band. Ask again only for a worse band, increased risk or extra budget. Never extend consent to another task or delivery.

Record stops in plan.md when present. Tell the user what remains and when the affected windows reset if known. If a hard limit applies and the reviewer in `review_roles` is an Astra role, add that paid credits cost about four times as much per token for Astra as for Sol, and that `codex-copilot set review-model sol` switches.

## 3. Plan in the main thread

Plan in main. Read affected callers, tests, configuration and exports. Transcribe existing Plan-mode work without repeating research. Ask only about material unresolved decisions, scope expansion or missing authorization for risky actions.

- L1 needs only `plan.md`. For L2/L3 write `spec.md` first. When the user already confirmed the goal, scope, approach and risks, transcribe and freeze those decisions directly. Otherwise resolve material gaps with the user before freezing. Then write `plan.md`.
- Cite existing requirements by path and section. Keep decisive constraints in the frozen spec when required. Log later deviations and affected checks in the plan.
- Use task-files.md. Keep detailed plans, runnable acceptance checks and commit points (including initial baseline, §7) in task files. In chat, briefly summarize steps and call cap. Include links, material open decisions and first unfinished check. Never repeat file contents unless explicitly requested. Proceed within authorization. Planning only: skip quota and stop after writing.

## 4. Dispatch

Use roles by exact name. Read-only children return summaries and never write.

- Explore: `copilot_scout` (Luna High).
- Write: `copilot_terra_worker` (Terra High). One writer at a time, steps in order.
- Review: for the first review take the role from `review_roles` in `status --json`: `review` for L1 and L2, `final_review` for L3. Do not infer it from the plan type.

Before counting or dispatching, verify the selected role is loaded and the executing client lists its exact model and effort. Use that client's role list and catalog (`codex debug models` for the matching CLI). Reuse evidence while client and role stay unchanged. PATH-only doctor results cannot establish Desktop support. If unverified, pause the affected call and explain the gap. Missing unrelated models do not block it. Never silently substitute.

Give each child only its own steps and acceptance commands. Include relevant constraints, dependencies and scope limits in each independently testable step. One call can cover several steps in order. The reviewer also gets the candidate hash, frozen spec and decision log where present. Scouts and writers never get the spec.

Compare `git status --porcelain` before and after every read-only child. Stop and report changes. This cannot detect edits within an already modified file or prove sandbox enforcement. For reviews also compare the candidate trees.

## 5. Budget

Count actual child calls only, including scouts and continuations. Reserve mandatory review before spending any call, including on exploration. Main implementation, fixes and self-checks consume no child calls. Quota still applies.

| Path | First round | Total cap | Included fix round |
|---|---|---|---|
| L0 or L1 main self-check | 0 | 0 | none |
| L1 main + review | 1 | 2 | one main fix and same reviewer |
| L1 Terra + self-check by main | 1 | 1 | none |
| L1 Terra + review | 2 | 2 | none |
| L2 or L3 Terra + review | 2 | 4 | one original pair |

For a fix round continue the original writer session if delegated and the original reviewer session once each. Keep role, model and effort even if preferences or plan type change. Recheck quota and capability. If a required session cannot be verified or resumed, pause with the remaining budget intact. A new agent using the same model is not a continuation.

Log quota band and role pins at dispatch in plan.md. Increment only for a call actually made and add its session reference when returned. Record stops without charging a call. At the cap stop before any extra call and ask the user. Only explicit approval may extend the default budget, up to three fix rounds total.

## 6. Accept

Before marking ACCEPTED, check the actual changes and callers against §1. For every L1 task, recheck all six reasons and update the Review line. If review is newly required, reconcile the budget and keep the task open. Passing tests cannot replace required independent review of the final candidate.

Check returns against the plan. Retain completed steps and evidence. Name the owner and next check for missing work, unverified changes and external blockers. Main may finish outstanding implementation after the writer stops. Record why. Takeover preserves calls, fix counts and original session requirements (§5).

Continue independent work within scope and budget. Report review separately from acceptance. Keep the task open until required checks pass. On resume, recheck evidence against the criteria below.

Run the current step's check. At planned commit points apply §7 after required checks and review. L1 verifies affected behavior, L2 adds integration and the full suite, L3 also exercises failure and recovery. Repository and release requirements always apply. Reuse passing evidence only for the same candidate, environment and scope. Repeat affected checks when any differs, including after fixes.

Without a design checkpoint, main checks the rendered UI changes and affected interactions against requirements and references. For small edits check only the affected area. Reuse valid evidence. Use authorized safe test environments and synthetic or redacted data only. Never change live data. Report gaps, never assume approval.

Freeze an independently reviewed candidate with `tools/snapshot.py` per task-files.md. Give the reviewer the hash and command to recompute at review start and end. On failure or drift, record the gap and withhold the verdict. Log the verdict in plan.md. P0/P1 block acceptance and become fix steps within budget. Record P2 only.

## 7. Deliver and archive

Append related delivery checks to the same plan when present. Planning or development never authorizes delivery. Check the user’s authorization for each action. Permission for one action never implies permission for another. For delivery alone reuse the identical verified candidate and applicable evidence without manufacturing a development task or repeating unchanged review. Revalidate differences under §6.

- Commit independent, verified, revertible units within authorization after §6. Group steps sharing a review. Never split for commit count, add model calls or repeat review for checkpoints.
- At the first ready unit without commit permission, ask once per task for local commits (this unit or all eligible units in this task). Record the request and decision in the existing plan if present. Never re-ask after refusal. Without permission, preserve staging and continue allowed development.
- Before staging or committing inspect the diff, new files and index. Preserve unrelated staging and changes. Clarify inseparable scope first. Verify the commit and remaining changes. Local commit, push and release each need separate permission.
- Before handoff, recheck Git status. Report the latest commit or lack of one, pending changes, reasons and risks.
- Before installing preview changes and protect existing user files. Verify with `doctor` or equivalent.
- For push verify target and remote result.
- For release check authorization, version, CI, target and recovery plan, then verify the public result.
- Separately verify authorization, grantee and least privilege before a first trust grant. Changes to code enforcing trust are L3.

Archive existing task files together on acceptance per task-files.md.

## 8. Persistent

Suggest Persistent only for a long task with a clear goal that can be checked automatically. The user turns it on with the infinity button in Desktop. Say it uses noticeably more quota.

## Avoid loops

1. Avoid duplicate checks. Run a required full suite once at final acceptance and once per changed fix round.
2. Stop after two consecutive real acceptance failures on a step. Write what happened under "Surprises and findings" in plan.md and ask the user. No third attempt. A failure before tests run (permission, path, cache) does not count. Fix the command once and record it in the step.
3. Use `/compact` at milestones. Start a separate task only for an unrelated goal.
4. Add a rule only for a recorded real problem. Fix review defects in code first.
