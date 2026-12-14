# Routing policy

## Classify before quota

Use the same entry gate for implicit and explicit invocation. Read applicable repository constraints, confirm authorization and examine only the likely entry point, shared paths and acceptance checks.

Before beginning a run or writing, compare the requested observable behavior with
the current behavior. A bounded implementation that changes accepted inputs,
outputs or error behavior is at least L1, even for a single file, a temporary
sample, a small patch or a request for independent review. Apply the higher level
when other scope or risk factors require it.

| Scope | Treatment |
| --- | --- |
| Explicit `$codex-copilot plan` or a Plan + Spec request limited to planning | Draft in chat by default using [Plan and Spec](context.md#plan-and-spec); use project Markdown only on explicit request, then stop. |
| Ordinary questions, explanations, translations, or other plans without implementation | Exit orchestration. No quota query or run state. |
| Read-only diagnosis or review | Keep it read-only. Use a named independent read-only agent only for a bounded result. A later fix is reclassified with the same consumed budget. |
| L0 micro-edit | Confirm behavior, public contracts and delivery paths are unchanged. Self-verified edits exit before quota or ledger. If independent review is required, reserve a managed L0 review and keep the edit in the parent. |
| L1 bounded implementation | A single accountable writer can implement and verify a local change. Default to actual Terra High dispatch. Independent review is required unless the exception below applies. |
| Ordinary L2 | Root cause is unresolved, or the implementation spans modules while preserving established contracts. Narrow diagnosis and finish with independent review. |
| Heavy L2 or L3 | Decide a cross-module contract, migration or staged transition, or touch such areas as security/permissions, payments, concurrency, managed installation or a broad and hard-to-reverse behavior. Require independent planning and final review. |

An L1 may declare self-review only when the scope is local, contracts and shared paths are unchanged, objective acceptance is available, and the user and repository permit it. Regressions, behavior changes, ambiguous evidence and shared-path edits require independent review. For mixed work, use the highest risk in the shared delivery. At a scope change, stop expanding the diff, reclassify and preserve earlier calls. Keep potential high-impact work read-only while scope is unresolved.

## Models and writer

- `gpt-6.1-terra` High, current catalog tier 3, is the default actual L1 writer. The same verified parent model and effort may write directly if equally suitable. Heavy Terra is limited to one complete, independently verifiable scope under an accepted Plan + Spec. It is a single writer, with existing workspace permissions.
- `gpt-6-luna` High is a named, read-only scout. `gpt-6.2-sol` Medium handles ordinary reasoning, diagnosis and parent implementation. `gpt-6.2-sol` High handles independent planning and review. `gpt-6.3-astra` High is the explicit Premium L3 final reviewer. If Astra is unavailable for a non-quota reason, use the approved Sol High fallback. Max and Ultra are outside the workflow.
- Check `doctor --skip-quota --json` for `model_catalog` from PATH. A listed pair alone cannot establish Desktop access. Before a dispatch, verify the actual executing client's catalog (for example `codex debug models`), account access, and the loaded Desktop role. Pin the model and effort and display the current tier. Use the installed role rather than a generic agent. Terra requires Codex CLI 0.159.0+ and account access.
- Verify the actual parent model and effort from the active Desktop turn when available. Treat missing metadata as unknown; use the interaction tool when it matters to writer safety or cost. A saved default gives no evidence of the active turn. The Skill does not switch Desktop settings.
- Heavy work first checks the planner, final reviewer and at least one feasible writer. Prefer a suitable Terra child for a complete handoff. When implementation needs to stay in the parent, prefer reducing Sol High to Sol Medium in the same chat if Medium is sufficient. If the current model cannot serve at a suitable effort, suggest another supported selection. Verify the next active turn before writing. Using High or Astra for sustained writing needs a concrete reason or an explicit user choice. Verify the original parent writer's model and effort again before any rework.

## Persistent in Desktop

Only consider advice at an authorized development kickoff or delivery boundary.
Keep ordinary mode for README work, one permission fix or an isolated refactor.
For a migration with consecutive testable stages or a reproducible implement,
measure and correct loop, include the applicable options in the existing Start
read. For example, after verifying all the following conditions, use
`codex-copilot status --refresh --json --task-shape multi-stage --task-level L3 --ready --desktop-persistent-available`.
Use the actual level and `iteration` for feedback loops. Omit unverified flags.

- `--ready` means the operation, acceptance, environment, single writer, stop
  and authorized capacity through review and selected recovery are known.
  Without a permitted step or with only a locked GUI left, checkpoint.
- `--desktop-persistent-available` records that the current Desktop account
  offers the choice. A CLI listing alone cannot establish that. Advice checks
  a conservative Terra route, the applicable reviewer and heavy planner. The
  output never authorizes them. Missing evidence leaves ordinary options
  subject to the usual gate. A hard restriction pauses even an existing run.
- For `offer_persistent`, explain the concrete benefit, first delivery, stop,
  ordinary alternative and worst child count. Parent usage has no child-call
  cap. Offer the choice to the user only for this delivery. Never edit a
  setting. Verify the actual active Desktop turn before relying on the mode.
  Honor an existing explicit selection. Report unverifiable mode as unknown.
  Persistent cannot establish writer eligibility or replace High review.
- Stop expanding on goal completion, cancellation, drift, lost eligibility,
  reserve boundary, external blockage or stalled acceptance. Use the original
  checkpoint. No cross-chat grants, polling or automatic restarts.

## Heavy kickoff card

Show the selected route before planning. List the approved scope, active Desktop model and effort, the sole writer, each child's verified model, tier and effort, and the planned and authorized call counts. Confirm the user authorizes the complete budget, including the calls reserved for rework. Use the live catalog to fill the model fields. These Balanced L3 examples assume a verified Sol Medium parent in tier 2.

| Writer | Original roles | First delivery | One rework round | Authorized total |
| --- | --- | --- | --- | --- |
| Terra | Planner and reviewer each use GPT-6.2 Sol High (tier 2). The writer uses GPT-6.1 Terra High (tier 3). | 3 calls for planning, implementation and review | 2 calls for the original Terra and original reviewer. Rerun engineering checks between them. | 5, with the last slot reserved for review |
| Desktop parent | Planner and reviewer each use GPT-6.2 Sol High (tier 2). The parent writes in the active Desktop chat. | 2 calls for planning and review | 1 call for the original reviewer. The parent needs fresh write authorization and reruns engineering checks. | 3, with the last slot reserved for review |

Offer a separate [engineering repair](execution.md#engineering-repair-before-review) when test failures may need the original writer before review. Display the extra step and get approval at kickoff. Terra adds one call for a maximum of 6. A parent repair keeps the maximum at 3. Leave the flag off when the user chooses only review rework.

For a first-delivery-only budget, state the cap and the checkpoint if review finds issues. A user who selects a route with rework authorizes one bounded round within the approved scope. Return to the user if scope, writer, model or total budget must change.

For a Green L1 requiring review, default to 2 calls. If findings are likely,
offer 2 normally and 4 at most with the same Terra High writer and Sol High
reviewer. For a heavy Terra run with a concrete risk of an empty first attempt,
offer 3 normally and 6 at most, sharing one pre-review slot between no-candidate
recovery and engineering repair. Confirm the exact option, reserve, failure
conditions and stop before creating either [contract](execution.md#optional-recovery-contracts).
Check proposal-changing assumptions with synthetic inputs before planning.

## Quota and slots

| Band | Remaining | New Desktop routes |
| --- | --- | --- |
| Green | Five-hour ≥50% and weekly ≥35% | Light L1 Terra and any required reviewer. Ordinary L2 at most one exploratory/worker slot plus reviewer. Heavy first delivery takes 2 calls with a parent writer or 3 with Terra. The approved rework route provides 1 or 2 additional calls respectively. |
| Yellow | Five-hour ≥30% and weekly ≥20% | Light L1 Terra alone with self-review, or Terra then Sol High if independent review is required. A required-review L1 pauses if Terra cannot complete its part. L0 review-only and code-changing ordinary L2 reserve one reviewer. For a diagnosis without a change, one read-only discovery call may be used. Heavy pauses before planning or writing. |
| Red | Below the Yellow thresholds and at least 10% in both windows | Pause L2/L3. A light self-reviewed fix may remain in a suitable current parent if its tests can run. No default children, and a required review still blocks any write that cannot be reviewed. |
| Critical | Under 10% in either window or reached | No code change. Return a checkpoint and the next natural refresh. |
| Unknown | Unavailable | No Terra or heavy work. A permitted single managed independent review may remain available. |

When only one quota window is reported, use Green ≥60%, Yellow 30–59%, Red 10–29%, and Critical under 10% or reached. Use trusted quota from the gate. A completed, failed, cancelled or unresolved attempt stays consumed. Retain the historical strictest band and cumulative budget, including when scope is raised. Use the gate's `route_band` for eligibility after a [verified rollover](execution.md#resume-after-a-quota-window-change). User-provided allowances do not authorize calls.

An override must be scoped and explicitly authorized, and may not bypass the new Desktop route prerequisites, role or writer protections, the call limit or the closing reserve. Legacy runs retain their existing policies. Never suggest or use reset credits.

## Native dispatch

Begin one run as described in [execution.md](execution.md#desktop-development). Use a canonical UUID for the run and a new UUID per call:

```text
codex-copilot _delegate dispatch --run-id <uuid> --request-id <uuid> \
  --task-level <L0-L3> --role <name> --phase <exploration|planning|implementation|final_review>
```

Call the named Desktop agent only once for a new result with `replayed=false`. Pass bounded scope, authority and acceptance, and wait for the actual result. Record `_delegate complete --run-id <uuid> --ordinal <n> --outcome <success|failure|cancelled|unknown> --session-id <native-uuid>`. A managed planner and required reviewer must have a successful bound session before their evidence is accepted. The Skill verifies Desktop receipts, and the ledger records the declared receipt. It cannot control actions outside the workflow.

For follow-up, use a fresh request UUID and `--followup-id` with the original request UUID. Read the bound session ID from the heavy rework reservation or `run status`. Use the native continuation for that session and keep role, model, tier, effort, profile and phase. Wait for the actual result and record its session ID under the new ordinal. Keep the original writer and reviewer sessions available until acceptance. If a required session cannot continue, return an incomplete checkpoint. For quota permission failures see [quota.md](quota.md).

## Final review continuation

Give the reviewer the user request, accepted specification if applicable, exact candidate, affected behavior and engineering results. Start review alongside CI when local checks support the candidate. Recheck a stalled review once after ten minutes and continue independent in-scope work while it runs.

For heavy rework, give the original writer only the findings and their acceptance checks. Use the same chat and run, then send the repaired candidate and fresh engineering results to the original reviewer. If the verdict still has findings, or the approved route, quota or session cannot support the next step, record a checkpoint. See [the rework and recovery sequence](execution.md#one-heavy-rework-round).
