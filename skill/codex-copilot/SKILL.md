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

Treat high-impact changes such as permission boundaries, managed installation, or irreversible migrations as L3 (always heavy). Other heavy tasks are L2. L1 needs independent review for behavior changes, regressions, shared paths or when required by the user or project. Never downgrade because quota is low.

## 2. Read quota

At kickoff and before every child dispatch, run `codex-copilot status --json` (cached for 60 seconds). A hard limit or `ordinary_usage_blocked` always takes precedence. Missing JSON is a failed check, not a quota band. Use `band_label`:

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
- Review: for the first review take the role from `review_roles` in `status --json`: `review` for L1 and L2, `final_review` for L3. Do not infer it from the plan type.

Before counting or dispatching, verify the selected role is loaded and the executing client lists its exact model and effort. Use that client's role list and catalog (`codex debug models` for the matching CLI). Reuse evidence while client and role stay unchanged. PATH-only doctor results cannot establish Desktop support. If unverified, pause the affected call and explain the gap. Missing unrelated models do not block it. Never silently substitute.

Give each child only its own steps and acceptance commands. The reviewer also gets the frozen spec and the decision log. Scouts and writers never get the spec.

Compare `git status --porcelain` before and after every read-only child. Stop and report changes. This cannot detect edits within an already modified file or prove sandbox enforcement. For reviews also compare the candidate trees.

## 5. Budget

| | First round | Fix rounds (default, max 3) |
|---|---|---|
| L1 | 2 calls (writer, reviewer) only when independent review is required | 0 |
| Heavy | 2 calls (Terra, reviewer) | 1 |

One fix round continues the original writer session once and the original reviewer session once. Keep the original role, model and effort even if preferences or plan type change. Recheck quota and capability. If the original session cannot be verified or resumed, pause with the remaining budget intact. A new agent using the same model is not a continuation.

After these checks and before each dispatch, update counters and log the quota band and role pins in plan.md. Add the session reference when returned. Log stops without consuming calls. At the cap, stop before any extra call and ask the user.

## 6. Accept

Run each step's acceptance command. Freeze the candidate with `tools/snapshot.py` per task-files.md. Give the reviewer the hash and command to recompute at review start and end. On failure or drift, record the gap and withhold the verdict. Write the verdict in plan.md. Turn P0 and P1 findings into fix steps. Record P2 only.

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
