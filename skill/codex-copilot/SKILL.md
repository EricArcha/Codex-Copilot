---
name: codex-copilot
description: Route Codex Desktop repository fixes and feature work to appropriate models, bounded agents and independent review. Use for requests to diagnose, implement or review a repository change. Ordinary questions and micro-edits need no orchestration.
metadata:
  short-description: Quota-aware Desktop development orchestration
---

# Codex Copilot

This workflow is for Codex Desktop. Only the user may manually redeem a reset credit. Never suggest, request, consume or invoke one, even if asked.

## Classify first

Read applicable repository instructions and inspect the smallest useful scope. Before a run or write, compare the intended observable behavior with the current behavior and identify authorized work, risk, acceptance and independent-review requirements using [routing.md](references/routing.md).

- Ordinary questions and L0 micro-edits that permit self-verification exit orchestration before doctor, quota, ledger or dispatch. Honor any known quota pause. If a micro-edit requires independent review, use the managed L0 review route.
- For read-only work, keep the requested scope read-only. Delegate diagnosis only when it has an independent, bounded result.
- For other work, classify first. A bounded change to accepted inputs, outputs or error behavior is at least L1. Ordinary L2 crosses existing module boundaries, and heavy L2/L3 needs independent planning and final review. Review is required by default. Never reduce classification because of quota.

## Route and execute

1. For managed routes, check installation with `codex-copilot doctor --skip-quota --json`, then use `status --json` and `profile show`. Consult [installation.md](references/installation.md) only for installation and recovery, and [quota.md](references/quota.md) for quota failures. Follow the existing authorization rules for configuration changes.
2. Begin the [Desktop execution run](references/execution.md#desktop-development). Show one line with model, tier and effort before dispatching a light task. Show the heavy role and budget card before planning. Notify users if optional measurement is enabled. Reuse the Start snapshot and UUID as described in [metrics.md](references/metrics.md).
3. For bounded L1 fixes, actually dispatch Terra 6.1 High unless the verified parent is already equally suitable Terra High or the gate denies the call. Keep Luna High read-only. Keep one writer and send narrow context. Report a real failure before using an eligible parent fallback.
4. For heavy tasks, ensure the planner, independent reviewer and at least one suitable writer can be arranged before planning. Dispatch Sol 6.2 High as the independent planning agent. Bind its completed session and accept the Plan + Spec before writing. Prefer Terra High when the whole approved implementation can be delegated and a third slot is available. Otherwise, if Sol Medium is sufficient, suggest lowering the current chat's effort and verify the active setting before writing. Escalate model/effort only for a concrete need or an explicit user choice. Hold a checkpoint when the required roles cannot run.
5. Run the [delegation gate](references/routing.md#native-dispatch) before each actual Desktop dispatch or continuation. Only a new successful reservation authorizes the named role. Record the actual session receipt. Run parent write authorization before the parent edits managed work. A worker with unknown write status must be resolved before the parent takes over.

Use the [data-plane workflow](references/execution.md#call-once-resume-honestly) for bulk generation, evaluation, repair or scoring. Consult [context.md](references/context.md) for long or paused work.

## Verify and finish

Review the actual diff against the request and acceptance. On unexpected scope, stop expanding the change, raise the level or independent-review requirement and preserve the consumed budget. Run repository checks, then dispatch required independent review on the verified candidate. Record engineering, parent self-review and independent review separately. Recheck fixes with the original reviewer when the remaining budget permits.

With missing required review or acceptance, return a checkpoint. Follow authorized delivery steps and wait for required CI. Before a release-candidate commit run `codex-copilot release-check --json` without changing global Git identity. End optional measurement once. If a child was dispatched, give a short `codex-copilot trace --run <uuid>` summary.
