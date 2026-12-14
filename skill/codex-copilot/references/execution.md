# Bounded Desktop execution

The execution owner enforces cumulative authorized starts, finite route exceptions and
small evidence stages. It is not a billing service or a general workflow engine. Only
managed entry points are enforced; the CLI cannot control Desktop parent turns or other
processes. Run and request IDs are canonical lowercase UUIDs, never task text or filenames.

## Desktop development

For managed development, set the level, profile, workflow and closing reserve once. After the user approves the [heavy kickoff card](routing.md#heavy-kickoff-card), begin a Green heavy run with the chosen original writer and one round of rework.

```text
codex-copilot run begin --run-id <uuid> --task-level L3 --profile balanced --workflow heavy \
  --review-rework terra --normal-calls 3 --worst-calls 5 --call-limit 5 --reserve-calls 1

codex-copilot run begin --run-id <uuid> --task-level L3 --profile balanced --workflow heavy \
  --review-rework parent --normal-calls 2 --worst-calls 3 --call-limit 3 --reserve-calls 1
```

Use `light` for L0 with mandatory review or bounded L1, with two call slots for L1 and one for L0 review. Only an eligible L1 can add `--self-review`. The second slot stays available if that L1 later requires independent review. Use `standard` for ordinary L2 and `heavy` for planned L2/L3. Omit `--review-rework` for the existing heavy route, including a first-delivery-only cap of 3 for Terra or 2 for the parent. The run binds the active Desktop thread UUID in `CODEX_THREAD_ID`. Perform managed mutations in that thread and bind independent child receipts to their separate session IDs.

- Heavy planning uses `copilot_planner` in phase `planning`. Record its actual completed session, then run `run accept-plan --run-id <uuid> --evidence-id <uuid>`. Keep the specification in chat by default; use project Markdown only on explicit request. If there is material scope change, reclassify, renew and accept planning evidence before expanding writes.
- Before the parent writes, run `run authorize-write --run-id <uuid>` using trusted quota. A Terra reservation also checks writer safety and the remaining review slot. A writer with unknown outcome blocks takeover. Resolve it with an actual bound session and definitive receipt before handing off.
- On scope change, run `run reclassify --run-id <uuid>` with the new `--task-level` and `--workflow` if needed. It requires independent review and retains consumed calls. A changed scope invalidates earlier planning acceptance. If the retained budget cannot cover the new route, return a checkpoint.
- Capture the [baseline](context.md#git-evidence) before any in-tree write and inspect overlapping dirty paths. After edits and local checks, [freeze the candidate](context.md#writer-and-review-handoff), then run `run verify --run-id <uuid> --engineering passed`.
- Dispatch required review after that check. Bind the actual reviewer session. Record `run verify --run-id <uuid> --review passed` only on a passing verdict with both candidate comparisons confirmed. For eligible self-review, record `--review self_passed` after inspecting scope and evidence. Use `run close --outcome completed` only when all required evidence passes. Follow [project record timing](context.md#explicit-handoff-and-project-records) for later documentation.

### Optional recovery contracts

Only for a newly approved run with a recent trusted Green Start, known account,
ordinary permission and comparable windows. Never add options on resume.
Use the original arguments plus the exact durable count when resuming a pause.

| Workflow | Options for `run begin` | Normal / worst / limit / reserve |
| --- | --- | --- |
| Heavy L2 or L3 | `--review-rework terra --pre-review-recovery` | 3 / 6 / 6 / 1 |
| Light L1 with required independent review | `--light-review-rework` alone | 2 / 4 / 4 / 1 |

Both require the original Terra writer. Neither accepts `--engineering-rework`
or self-review. Use fresh request UUIDs. At each boundary check `next_action`,
`eligibility`, `remaining_calls`, `candidate_id` and `pre_review_used`. Unspent
capacity never grants a step. The live gate checks again. Yellow may retain the
first L1 review only. Expanded actions require Green. Checkpoint scope changes.

1. For a first heavy implementation failure, reconcile the writer's explicit
   result with the entire pre-write baseline. Check ignored and external effects
   separately. On differences, cancellation, an incomplete comparison, uncertain
   effects or missing session, keep the actual receipt and checkpoint. Never
   invent success or a failed test. Only for confirmed empty failure record
   `_delegate complete --outcome failure --no-candidate` with run, ordinal
   and actual session. Preserve the bound plan, failure and consumed calls.
2. Confirm the original session can continue, the specific obstacle is resolved,
   the changed approach is authorized and review still fits. Keep proof in chat.
   Use its fresh UUID as `--recovery-evidence-id` on the implementation dispatch
   with `--followup-id` naming the failed request. Alternatively, after a
   successful first write and actual `--engineering failed`, continue that writer
   once without recovery evidence. Either use spends the same slot. Another
   failure stops. Skip the slot entirely on first success.
3. For both options, freeze each passing candidate with a fresh UUID. Add
   `--evidence-id <candidate>` on `run verify --engineering passed`, then
   `--candidate-id <candidate>` on review dispatch and `--evidence-id <candidate>`
   on the verdict. The reviewer compares the actual candidate at both ends.
   The ledger validates references only. Withhold verdict on drift.
4. Only a completed first review with findings permits a repair. Reconfirm the
   frozen contents and continue the latest successful implementation request
   with its `--followup-id` and the same `--candidate-id`. Fix only those
   findings. Recheck engineering, freeze a new UUID and use that UUID with
   the original reviewer's follow-up. Apply the [review sequence](#one-heavy-rework-round)
   with these additional flags. A second failure or lost session ends the attempt.
   First-pass success never spends unused slots.

### Review checkpoint

The read-only reviewer performs both comparisons, including on recheck.
The pending-review hook restricts parent commands even on pause. The parent
uses the reviewer's evidence and leaves the hook in place. Never require the
guarded parent to run Python or set `--engineering failed` to resolve drift.

If either comparison is blocked, incomplete or shows drift, the reviewer
reports the gap without a verdict. Record the actual call outcome and session
when available. A review that cannot finish is a failed call, distinct from a
completed review with findings. If later changes invalidate a completed review,
preserve its receipt. In either case withhold both review verdicts and use
`run close --run-id <uuid> --outcome paused`. Keep the original candidate,
affected D, drift or missing evidence, receipts and consumed budget in chat.

Resume only when the exact verified candidate can be checked again and the
original run permits the required review. A changed candidate needs fresh
engineering checks and review. If no permitted continuation remains, leave
the original run paused and obtain separate authorization for a new scope
and budget. Never fabricate findings to unlock rework.

### Engineering repair before review

For a new heavy run with separate approval, add `--engineering-rework` to
`run begin --review-rework terra` and use `--normal-calls 3 --worst-calls 6 --call-limit 6 --reserve-calls 1`.
For `--review-rework parent` add the same flag and keep 2/3/3/1.
This is one optional repair before first review. Leave unused calls unspent.

1. After the original writer completes, record a real failed check with
   `run verify --run-id <uuid> --engineering failed`. Keep the failure and
   the affected acceptance checks in chat. Withhold review.
2. Reserve an implementation follow-up in the original Terra session with
   a fresh request UUID and `--followup-id <original-writer-request-uuid>`.
   For a parent writer, verify the active chat model and effort and repeat
   `run authorize-write --run-id <uuid>`. Stay within the accepted scope.
3. Check the repair and rerun engineering checks. Record the actual outcome.
   A passing candidate proceeds to the first independent review. On another
   failure, an unavailable writer or a denial, save a checkpoint. Do not
   invent a verdict, start a replacement run or reuse the review repair.

### One heavy rework round

1. Record the first review's actual completed session as `--outcome success` when the review turn finishes and supplies a verdict. Use `run verify --run-id <uuid> --review failed` for findings on the engineering-verified candidate. A failed, cancelled, or unresolved review call does not supply that verdict.
2. Stay in the original Desktop chat and run. Limit the patch to issues identified in that review and covered by the accepted Plan + Spec. Confirm the original reviewer is available for native continuation before authorizing the write. For Terra, reserve the `implementation` follow-up with a fresh request ID and the original successful worker request as `--followup-id`. For a parent writer, verify the original model and effort in the active chat and run `run authorize-write --run-id <uuid>` again. Both gates check current quota, the original review route and capacity for the recheck before authorizing edits.
3. After the write finishes, check the repair diff against the first review's findings, rerun engineering checks and record `--engineering passed` again. In phase `final_review`, reserve the original reviewer's follow-up with a fresh request ID and the first review request UUID as `--followup-id`. Hand it the exact repaired candidate and the new results. Record its actual session receipt and verdict. Only a passing recheck permits completed closure.

Keep the first candidate, findings, repaired candidate reference and engineering results in chat or caller-owned artifacts. The ledger tracks opaque requests, session receipts, verdicts and their order. It relies on the caller for the actual candidate and parent model metadata.

If a role cannot continue, a gate denies capacity or quota, a finding exceeds the approved scope, or the recheck still finds issues, stop at a checkpoint. Keep the current candidate, results, open findings and receipt references. A paused eligible run can resume in its original chat with its original policy and durable count as described below.

### Resume after a quota window change

Use `run status --run-id <uuid> --json` first. `current_band` shows the last
observation, `effective_band` the historical strictest and `route_band` the
current Desktop gate. A paused run needs its original arguments, including
both rework options when used, plus `--resume-consumed <stored-count>`.
Stay in the original thread. Confirm evidence and session identity before
retrying the pending step through its normal gate.

A fresh App Server observation must show the limiting window expired and its
reset advanced. A weekly constraint can outlast a primary reset. Cache fallback,
a manual status refresh or the passage of time alone cannot lift a restriction.
Heavy work still requires Green. Preserve call counts, review reserve and any
allowance guard. Do not poll. Use a checkpoint if proof is missing.

## Evidence-based data-plane runs

A model comparison must first expand research, generation, internal validation, repair,
refinement, scoring, probes and review into normal/worst totals. Supply explicit
`--call-limit` and `--reserve-calls`. Stage caps default to 3 model calls each; choose
`--smoke-calls`, `--pilot-calls`, `--batch-calls` to cover the actual minimal pipeline.
Set `--comparison` for paired evaluations. Missing all budget fields creates an offline-only
run; partial budgets are refused. The worst-case plan may exceed the authorized limit:
that means partial delivery/checkpointing, never authorization to consume the worst case.

Optional `--quota-limit-pp <n> --quota-reserve-pp <n>` enables an account-observation guard
for this run only and emits a notice. It reuses a successful Start cache from the last
60 seconds. It neither changes the measurement preference nor fetches quota. Delta is
measured in the primary window from that cached baseline; a different/reset window is
not comparable and blocks the guard. Neither grants nor Green quota raise either limit.
The next turn can consume more than predicted: this is not exact per-task billing.

`run status --run-id <uuid> --json` reads local state only. It shows consumption, current
and strictest bands, reservations, grants, stage and separate engineering/effect/review
acceptance. Raw domain artifacts and hashes stay with the caller.

When the current candidate passed engineering and needs its last reserved
independent review, dispatch it through the original run after a fresh eligible
live quota observation. A recorded restrictive window must have expired and
advanced. Older L1 Terra-pair runs can recover with a retained live Red observation
and fresh eligible quota when reset metadata was never stored. The historical
band and used calls remain visible, and observation guards remain in force.

## Call once, resume honestly

Use the native `_delegate` gate in [routing.md](routing.md) for engineering subagents.
For data-plane calls, supply the prompt on stdin:

```text
codex-copilot model exec --run-id <uuid> --request-id <uuid> --category generation
```

Categories are research, generation, validation, repair, scoring and probe. This entry
uses GPT-6.2 Sol Medium, fixed read-only isolation, an empty stable working directory,
no user-config inheritance, and disabled shell, delegation, apps/plugins/hooks and other
host tools. It refuses a CLI missing the required feature flags. Do not pass model/config
or sandbox overrides. Standard output is model JSONL for the caller; stderr contains only
safe execution metadata. Timeout defaults to 120 seconds, maximum 1200 seconds. Native
Codex session persistence is used for explicit follow-ups; Copilot stores only opaque IDs,
not session contents. Backend-internal retries are not separately observable starts.

Every started attempt remains consumed, including timeout, failure, cancellation and an
uncertain interruption. Replaying a request returns its stored state without generation
or reconstructed output; never treat replay as permission to spawn. Keep original results
and failed receipts in caller-owned checkpoints. `_call reserve/complete` exposes the same
fixed data-plane policy for adapters; external completion/configuration remains declared,
not verified backend telemetry. Adapters must not spawn on a replay or overwrite receipts.

A follow-up uses a new request UUID and `--followup-id <previous-request-id>`. The completed
parent must have a bound session; kind, role/model/effort, phase and category cannot change.
Unresolved turns prevent overlapping resumes. Each continuation consumes another slot.

## Evidence before expansion

Record offline synthetic-protocol verification with a new opaque evidence UUID:

```text
codex-copilot run checkpoint --run-id <uuid> --stage offline \
  --outcome success --evidence-id <uuid>
```

Then run the bounded smoke stage to completion and checkpoint `--stage smoke`. A comparison
smoke must execute a successful independent `scoring` call and add `--scored`. It is interface
and pipeline evidence only, never formal effect acceptance. The pilot and each batch also
require `--paired --scored`, a successful scoring call and a new caller-owned evidence
reference. Only then may the next bounded tranche start. The caller verifies actual pair
identity, independence, protocol correctness and domain quality; boolean declarations and
opaque references do not let Copilot inspect those artifacts.

Two consecutive `--outcome blocked --blocker <protocol|interface|quality|runtime|budget>`
checkpoints of the same category pause model calls. Diagnose offline, then submit a new
offline success evidence UUID to resume the same stage. This never refunds calls or resets
the stage cap. A fresh batch checkpoint must include new successful calls, not prior evidence.

Update `--engineering passed|failed`, `--effect passed|failed`, `--review passed|failed`
with a successful checkpoint. A comparison cannot mark effect not_required; passed effect
requires formal paired scoring. `run close --outcome completed` refuses missing acceptance
or unresolved calls. Use paused/failed to deliver an honest checkpoint. Publication eligibility
is only an acceptance declaration, not publishing approval or a replacement for repo gates.

## Finite exceptions and recovery

Only when the user explicitly authorizes the particular exception:

```text
codex-copilot grant --run-id <uuid> --grant-id <uuid> --phase final_review \
  --category review --count 1 --expires-in 600 --user-authorized
```

Pass `--grant-id` on the intended dispatch. It is scoped to the current stage, phase and
category; replaying grant creation does not refill or extend it. It cannot broaden model,
effort or writer policy, raise the total budget, consume a closing reserve for ordinary
work, or bypass missing quota/evidence gates. Do not interpret a general “continue” as
unlimited exceptions. An unavailable grant requires a checkpoint or a specific new grant.

Old traces remain legacy declarations. To recover one, explicitly confirm at least the
retained maximum ordinal/consumed count using `run begin --resume-consumed <n>` with a
budget covering previous consumption. Missing history is never automatically assumed zero.
For a paused durable run, repeat its original budget with `--resume-consumed` equal to the
stored count and repeat the original rework options exactly. The
run resumes with the same caps, strictest band and call receipts. A live Green refresh
updates the account observation while the approved call limit and consumed count stay fixed.

For an older Terra run paused at 3/3 after a review with findings, retain the paused ledger
and hand off the accepted Plan + Spec, exact candidate, engineering results, unresolved
findings and original run, request and receipt references. Repeating `run begin` with
`--resume-consumed 3` can reopen the same budget and provides zero additional calls.
If the user explicitly authorizes a separately scoped repair with its own budget, record
the old 3/3 and new cap in the handoff and start a separate run for that repair. Classify
it by its actual scope and satisfy all planning and review requirements for that route.

Unknown, corrupt, unsupported or unwritable state is preserved and fails closed. Do not delete it
to regain capacity; no destructive recovery is provided.
