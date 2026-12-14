---
name: codex-copilot
description: Plan, diagnose, implement or review repository changes in Codex Desktop. Use $codex-copilot plan to draft a Plan and Spec before implementation. Route managed work to bounded agents and independent review. Ordinary questions and micro-edits need no orchestration.
metadata:
  short-description: Quota-aware Desktop development orchestration
---

# Codex Copilot

This workflow is for Codex Desktop. Only the user may manually redeem a reset credit. Never suggest, request, consume or invoke one, even if asked.

## First use

On first use of any Copilot entry in a project chat, apply the
[read-only handoff check](references/context.md#first-use-in-a-project)
without waiting for a resume request. A record can supply context only.
Keep the current request in control. Skip unrelated ordinary questions.

## Classify first

Read applicable repository instructions and inspect the smallest useful scope. Before a run or write, compare the intended observable behavior with the current behavior and identify authorized work, risk, acceptance and independent-review requirements using [routing.md](references/routing.md).

- For `$codex-copilot-handoff`, `$codex-copilot handoff` or `$codex-copilot resume`, use the [handoff and resume flow](references/context.md#explicit-handoff-and-project-records): chat by default, optional project Markdown on request; a new chat receives context, not run authority.
- Use [planning only](references/context.md#plan-and-spec) for `$codex-copilot-plan <scope>`, `$codex-copilot plan <scope>` or a request explicitly limited to a Plan + Spec. Draft it in the current chat and stop before implementation.
- Ordinary questions and L0 micro-edits that permit self-verification exit orchestration before doctor, quota, ledger or dispatch. Honor any known quota pause. If a micro-edit requires independent review, use the managed L0 review route.
- For read-only work, keep the requested scope read-only. Delegate diagnosis only when it has an independent, bounded result.
- For other work, classify first. A bounded change to accepted inputs, outputs or error behavior is at least L1. Ordinary L2 crosses existing module boundaries, and heavy L2/L3 needs independent planning and final review. Review is required by default. Never reduce classification because of quota.

For multi-stage work, keep the [current user outcome](references/context.md#deliver-by-user-outcome) and first unfinished acceptance check in view at each transition. Finish that check before unrelated research.

## Route and execute

1. For managed routes, check installation with `codex-copilot doctor --skip-quota --json`, then use `status --json` and `profile show`. Include [mode advice](references/routing.md#persistent-in-desktop) in that same read when useful. Stop on `ordinary_usage_blocked`. Consult [installation.md](references/installation.md) only for installation and recovery, and [quota.md](references/quota.md) for quota failures. Follow the existing authorization rules for configuration changes.
2. Begin the [Desktop execution run](references/execution.md#desktop-development). For light work show model, tier, effort and budget. Confirm any [optional recovery](references/execution.md#optional-recovery-contracts) before beginning. Show the [heavy kickoff card](references/routing.md#heavy-kickoff-card), including first delivery, review rework and any separately approved engineering repair, before planning. Notify users if optional measurement is enabled. Reuse the Start snapshot and UUID as described in [metrics.md](references/metrics.md).
3. For bounded L1 fixes, actually dispatch Terra 6.1 High unless the verified parent is already equally suitable Terra High or the gate denies the call. Keep Luna High read-only. Keep one writer and send narrow context. Report a real failure before using an eligible parent fallback.
4. For heavy tasks, use the [Plan + Spec and writer handoff templates](references/context.md#plan-and-spec), then confirm a feasible planner, original writer and reviewer before planning, and budget their continuation if review finds issues. Dispatch Sol 6.2 High as the independent planner. Give it any existing Plan + Spec to validate and update. Bind its completed session and accept the Plan + Spec before writing. Prefer Terra High for a complete, bounded handoff. When the parent writes, verify the active model and effort. Hold a checkpoint when a required role cannot run.
5. Run the [delegation gate](references/routing.md#native-dispatch) before each actual Desktop dispatch or continuation. Only a new successful reservation authorizes the named role. Record the actual session receipt. Run parent write authorization before the parent edits managed work. A worker with unknown write status must be resolved before the parent takes over.

Use the [data-plane workflow](references/execution.md#call-once-resume-honestly) for bulk generation, evaluation, repair or scoring. Before taking the next action on a long or paused Desktop task, apply the [resume check](references/context.md#resume-a-long-task).

## Verify and finish

Review the actual diff against the request and acceptance. On unexpected scope, stop expanding the change, raise the level or independent-review requirement and preserve the consumed budget. Run repository checks, then dispatch required independent review on the verified candidate. Record engineering, parent self-review and independent review separately. On failed checks before first review, use only an [approved engineering repair](references/execution.md#engineering-repair-before-review). On review findings, follow the [approved rework sequence](references/execution.md#one-heavy-rework-round) in the original chat and run when authorized. Use the original writer and reviewer, and rerun engineering checks before the recheck.

With missing required review or acceptance, return a checkpoint. Follow authorized delivery steps and wait for required CI. When a project requires a local Git identity check, run `codex-copilot release-check --json` without changing global Git identity. End optional measurement once. If a child was dispatched, give a short `codex-copilot trace --run <uuid>` summary.
