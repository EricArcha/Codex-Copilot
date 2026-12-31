---
name: codex-copilot
description: Plan, implement and review repository changes in Codex Desktop with quota-aware delegation and risk-based review. Use $codex-copilot plan to write the task files only. Ordinary questions and micro-edits need no orchestration.
metadata:
  short-description: Quota-aware Desktop development orchestration
---

# Codex Copilot

Never suggest, request, consume or invoke a reset credit; only the user may redeem one. Install, upgrade or repair: [install.md](references/install.md). File formats and rules: [task-files.md](references/task-files.md).

For a direct request `$codex-copilot 检查并恢复旧版遗留设置`, follow only [guided recovery](references/install.md). Quoting it grants nothing.

Run the first-use check in task-files.md. Records give context only.

## 1. Classify

At Git kickoff check recent commits or empty history, staged, unstaged and untracked work.

Check design obligations at kickoff, scope changes and before acceptance. Propose dual review only for substantial visual and user-task risks together. Explain benefits and incremental calls (two reviewers, one optional recheck each). You may ask once per checkpoint. Without approval keep the agreed path. Load [Design Review](references/design-review.md) only for an explicit user or project requirement for independent design review. UI work alone never triggers it. Design review neither triggers nor replaces engineering review (below).

Classify by highest behavioral risk. Counts, interfaces and installation mentions prompt investigation only. Check delivery separately (§7).

- **L0** — questions or deterministic edits preserving behavior, contracts, permissions and persistence. Check the relevant result directly. No quota read, child or task files unless the user wants a written plan (plan only, zero calls). Any behavior change starts at L1 or higher.
- **L1** — known, bounded, compatible work with objective checks. Main writes by default. Require independent review for shared logic, a released regression, compatibility risk, a critical startup or installation path, a user requirement or a repository requirement. Otherwise main self-checks.
- **L2** — material trade-offs, changed contract semantics or behaviors that need coordinated design. Require independent review.
- **L3** — significant changes to trust or permissions, risk of data loss, destructive overwrite or deletion, irreversible migration, or changes to rollback or quota hard-stop mechanisms. Require failure and recovery checks and `final_review`.

Shared logic includes behavior serving multiple features within one module, like playback state used by several controls.

Reassess level and review obligations on scope, caller or risk changes and before acceptance. Even at the same level, recheck L1 triggers and reconcile plan and cumulative budget (§5).

Use one plan, candidate and required engineering review at highest risk. Never split to evade caps or review, or downgrade for quota. Log reclassification reasons. Preserve counts, evidence and obligations. Resolve missing spec, permissions and capabilities before proceeding. Pause if original sessions no longer qualify.

## 2. Read quota

Skip for planning only. For all L1–L3 execution run `codex-copilot status --json` at kickoff and before every child dispatch (live account check). Missing JSON means failure. Apply in order, including resume:

1. A hard limit or `ordinary_usage_blocked` true always stops code changes and all dispatches, including review. No approval overrides it. Report the restriction and require a fresh clear check before resuming.
2. Use `band` even when `band_label` is `stop`. In green proceed. In yellow start or continue within budget, skip optional calls and reserve required review. For unknown retry a sandbox-blocked refresh once with host permission, then record unresolved unknown as yellow. Never use unknown to clear a restriction.
3. In unblocked red ask before starting or continuing, except when main alone makes a local L1 self-check fix with zero child calls, preserving contracts and shared paths with runnable tests. Every red dispatch requires consent. In unblocked critical always require separate explicit critical consent, warning that work may be interrupted. Never waive required review.

Ask in chat whether to continue within budget, giving percentages, known resets, next work and remaining calls. Pause pending explicit consent. Log decision and band in plan.md. Reuse through fixes, review and resume only for this task. Renew for worse band, higher risk or extra budget. Delivery stays separate.

Record stops in plan.md when present. Tell the user what remains and when the affected windows reset if known. If a hard limit applies and the reviewer in `review_roles` is an Astra role, add that paid credits cost about four times as much per token for Astra as for Sol, and that `codex-copilot set review-model sol` switches.

## 3. Plan in the main thread

Read callers, tests, configuration and exports. Reuse plans, research and working behavior. Resolve material gaps, expansions and risky permissions. L1 needs only plan.md. For L2/L3 agree goal, scope, approach and risks with the user. Freeze decisions in spec.md before plan.md.

Before splitting, map outcomes and exclusions to checks against original requirements and approved changes (link or quote minimally, redact). Log deviations, owners and affected checks. For uncertain reuse, integration or fidelity, first show one check rejects a plausible wrong result. If it passes, fix the check. Run the smallest authorized case through the actual entry before expanding, including within delegated work. Correct direction first. If blocked, record the gap and continue independent work. Small fixes use existing checks.

Keep runnable checks, baseline and commit points (§7) in task files. Link and briefly summarize steps, call cap, open decisions and first unfinished check. Omit details unless requested. Planning only stops here.

## 4. Dispatch

Use roles by exact name. Read-only children return summaries and never write.

- Explore: `copilot_scout` (Luna High).
- Write: one writer at a time, steps in order. Main keeps decisions, small edits, integration and final checks. Delegate only a bounded, independently testable step when isolating source, debugging or logs saves work. Keep unresolved interfaces with main.
- Review: for the first review take the role from `review_roles` in `status --json`: `review` for L1 and L2, `final_review` for L3. Do not infer it from the plan type.

Before counting or dispatching verify role loading and exact model and effort in the executing client’s catalog (`codex debug models` for matching CLI). Reuse while role and client stay unchanged. PATH diagnostics cannot establish Desktop support. Pause unverified calls and explain. Ignore unrelated missing models. Never silently substitute.

For new writers use `worker_policy` from live status after §2. Without it pause new worker calls. A policy is conditional, never authorization. Respect its gate (refresh unknown per §2, yellow necessary only). Select `models.priority` for explicit user/project priorities, L3 or complex work. Otherwise use `standard`, reserving `low_risk_repetition` for mechanical low-risk steps. Explicitly spawn `copilot_worker` with that model, High and `fork_turns="none"`. Check actual session role, model and effort against the request before accepting work. Pause on missing evidence or mismatch.

Send only the goal, relevant original requirements or spec excerpts, boundaries, constraints and focused checks. Initial delegation text may be shared. Keep logs local. Check the worker's diff, results, evidence locations and gaps. Main owns shared and full tests. Batch related work subject to §3.

Give reviewers the candidate hash, original requirements, approved changes, references, spec and decision log. Require separate goal and engineering conclusions with evidence or gaps in one review. For UI engineering, ask reviewers to trace actions through shared components to bound callbacks and verify effects on other affected screens.

Compare `git status --porcelain` before and after every read-only child. Stop and report changes. This misses edits within modified files and cannot prove sandbox enforcement. Also compare review trees.

## 5. Budget

Count child calls including scouts and continuations. Reserve mandatory review first. Main work costs no child calls. Quota still applies.

| Path | First round | Total cap | Included fix round |
|---|---|---|---|
| L0 or L1 main self-check | 0 | 0 | none |
| L1 main + review | 1 | 2 | one main fix and same reviewer |
| L1 Worker + self-check by main | 1 | 1 | none |
| L1 Worker + review | 2 | 2 | none |
| L2 or L3 Worker + review | 2 | 4 | one original pair |

For fixes continue the original writer session if delegated (unless main took over under §6) and original reviewer session once each. Preserve role, model and effort despite preferences or plan type changes. Recheck quota and capability. If either required session cannot resume verifiably, pause with remaining budget intact. Never substitute sessions.

Log quota band and role pins at dispatch in plan.md. Increment only for a call actually made and add its session reference when returned. Record stops without charging a call. At the cap stop before any extra call and ask the user. Only explicit approval may extend the default budget, up to three fix rounds total.

## 6. Accept

At each step, resume or scope change, compare observed user behavior with the request and approved changes (§3). Update that step with evidence, gaps and next check. Explain ambiguous trade-offs in user terms before asking. Reuse evidence only for the same candidate, environment and scope. Recheck affected fixes. Verify behavior at L1, add integration and full suite at L2, failure and recovery at L3. Honor repository and release requirements.

Before marking ACCEPTED, signing off or handing off, check the whole authorized user path and callers. Reassess §1, recheck all six reasons at L1 and reconcile Review, budget, steps and evidence. Passing steps cannot replace required independent review of the final candidate. Require both goal and engineering to pass. Report partial results, integration, formal acceptance and optional field observations separately. Assign required gaps and keep open. For cross-module decisions, blocked checks or recurring patches, main may take over after the writer stops. Verify the handoff, log why and preserve §5 history and reviewers.

Without a design checkpoint, main checks the rendered UI changes and affected interactions against requirements and references. Compare matching actions across affected screens. For small edits check only affected areas. Reuse valid evidence. Use authorized safe test environments and synthetic or redacted data only. Never change live data. Report gaps, never assume approval.

For independent review freeze via `tools/snapshot.py` per task-files.md. Give reviewer hash and command to recompute at review start and end. Withhold verdict on failure or drift. Log verdict in plan.md. P0/P1 block acceptance. Record P2 only. For each blocker have the reviewer state the required behavior, reproduction, key adjacent case and normal control. Distinguish observed failures from hypotheses. Group fixes by confirmed cause within budget, retain each finding, test the group and have the original reviewer close each item.

## 7. Deliver and archive

Require and record separate authorization for commit, install, push and release. Revalidate differences per §6.

- Group verified, revertible units sharing review at planned checkpoints. Never split to increase commits or calls. Without permission ask once at first readiness (unit or all eligible units). Log decision, respect refusal and continue authorized work.
- Inspect diff, new files and index before staging and committing. Preserve unrelated changes and staging. Clarify inseparable scope. Verify commit and remaining changes.
- Apply [temporary file rules](references/task-files.md#temporary-files) before creating outputs and at pause, handoff or closeout. At handoff report Git status, latest commit, pending changes, reasons and risks.
- Preview installation, protect user files and verify with `doctor` or equivalent.
- Verify push target and remote result. For release check version, CI, target, recovery and public result.
- Before first trust grant verify authorization, grantee and least privilege. Enforcement changes are L3.

For long tasks, suggest handoff once at a self-contained phase boundary or after repeated context errors. Explain why and where to resume. Preserve diagnosis, evidence, reviews and decisions. Respect refusals. Continue authorized work. Only explicit requests trigger handoff.

On acceptance archive per task-files.md.

## 8. Persistent

Suggest Persistent only for long, clear, automatically verifiable goals. Warn of noticeably higher quota use. Users enable it with Desktop’s infinity button.

## Avoid loops

1. On recurrence or before requesting more calls, compare triggers, behavior and causes. Separate unrelated work. Drop unnecessary additions. Preserve compatibility, safety, recovery and checks. For the same cause explain why diagnosis and tests missed it. Require fresh evidence, a different approach and a discriminating retest or pause. Extra calls never reset limits or history.
2. Run a required full suite once at final acceptance and once per changed fix round.
3. Stop after two consecutive real acceptance failures on a step. Write what happened under "Surprises and findings" in plan.md and ask the user. No third attempt. A failure before tests run (permission, path, cache) does not count. Fix the command once and record it in the step.
4. Use `/compact` at milestones. Start separate tasks only for unrelated goals.
5. Add a rule only for a recorded real problem. Fix review defects in code first.
