---
name: codex-copilot
description: Plan, implement and review repository changes in Codex Desktop with quota-aware cheap child agents and one independent review. Use $codex-copilot plan to write the task files only. Ordinary questions and micro-edits need no orchestration.
metadata:
  short-description: Quota-aware Desktop development orchestration
---

# Codex Copilot

Never suggest, request, consume or invoke a reset credit; only the user may redeem one. Install, upgrade or repair: [install.md](references/install.md). File formats and rules: [task-files.md](references/task-files.md).

On first use in a project chat, run the handoff check in task-files.md. A record is context only; the current request stays in control.

## 1. Classify

Ordinary questions and L0 micro-edits: do them directly. No task files, no quota read.

A task is heavy if any of these holds. Otherwise it is light (L1: local and objectively checkable):

- It changes 5 or more files, or crosses 2 or more modules.
- It adds or changes an external interface, data structure or config format.
- It migrates data or does something irreversible.
- It has 2 or more viable approaches to choose between.

L3 is always heavy. Never downgrade a task because quota is low.

## 2. Read quota

At kickoff and before every child dispatch, run `codex-copilot status --json` (cached for 60 seconds). Use `band_label`:

- `enough`: proceed.
- `tight`: a task already started (heavy: the user confirmed its spec; light: its plan.md exists) may finish within the caps in plan.md, fixes and review included. Start no new heavy task.
- `stop`, or `ordinary_usage_blocked` true: dispatch no child at all, not even an approved review. Only when `band` is `red` may the parent do a light fix and self-review it, and only if the change is local, keeps contracts and shared paths, and its tests run. With `band` `critical` or a hard limit, change no code. Record the stop in plan.md, then tell the user what is left and when the window resets.
- `unknown`: if the sandbox blocked the refresh, retry once with host permission. If it is still unknown, treat it as `tight` and record that; do not keep rereading.

When a hard limit is reached, say so and stop. If the reviewer in `review_roles` is an Astra role, add that paid credits cost about four times as much per token for Astra as for Sol, and that `codex-copilot set review-model sol` switches.

## 3. Plan in the main thread

Plan yourself; there is no planner child. Read the code the change touches (callers, tests, config, exports). Ask the user only about decisions that need them. If a Plan-mode plan is already in the chat, transcribe it into the files and do not research again.

- Heavy: write `spec.md`, ask the user to confirm it, freeze it, then write `plan.md`.
- Light: write `plan.md`.

Then summarize `plan.md` in chat (steps and call cap) and proceed. Wait only if a decision needs the user.

Use the templates in task-files.md. Write each step so a cheap model can follow it. If the user asked only for a plan, stop after writing the files.

## 4. Dispatch

Use roles by exact name. Read-only children return summaries and never write.

- Explore: `copilot_scout` (Luna High).
- Write: `copilot_terra_worker` (Terra High). One writer at a time, steps in order.
- Review: one independent reviewer. Take its role from `review_roles` in `status --json`: `review` for L1 and L2, `final_review` for L3. Do not infer it from the plan type.

Give each child only its own steps and acceptance commands. The reviewer also gets the frozen spec and the decision log. Scouts and writers never get the spec.

After every read-only child, run `git status --porcelain`. If it changed, stop and report.

## 5. Budget

| | First round | Fix rounds (default, max 3) |
|---|---|---|
| L1 | 2 calls (writer, reviewer) only when independent review is required | 0 |
| Heavy | 2 calls (Terra, reviewer) | 1 |

One fix round is one writer call plus one reviewer re-check. Before each dispatch, update the counters in plan.md and record the quota band. Log every dispatch and every quota stop in the plan.md table. At the cap, stop and ask the user.

## 6. Accept

Run each step's acceptance command. Freeze the candidate with the snapshot command in task-files.md (it leaves your index alone and excludes the task files) and give the reviewer the tree hash. The reviewer runs the same command and compares hashes. Write the verdict in plan.md. Turn P0 and P1 findings into fix steps; record P2 only.

## 7. Archive

When accepted, move `spec.md` and `plan.md` together to `.codex-copilot/tasks/archive/<YYYY-MM-DD>-<slug>/`.

## 8. Persistent

Suggest Persistent only for a long task with a clear goal that can be checked automatically. The user turns it on with the infinity button in Desktop. Say it uses noticeably more quota.

## Avoid loops

1. Run only the current step's acceptance command. Run the full test suite once at final acceptance and once after each fix round.
2. If the code has not changed, do not rerun the same check.
3. If a step's acceptance fails twice in a row, stop. Write what happened under "Surprises and findings" in plan.md and ask the user. Do not try a third time. A command that failed before any test ran (permission, path, cache) does not count: fix the command once and write the working command into the step's acceptance.
4. Keep one task per chat and `/compact` at milestones. Start a separate task for unrelated requests such as releases, README or installation.
5. Add a new rule only for a recorded real problem. When review finds a defect, fix the code first.
