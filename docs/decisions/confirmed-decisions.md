# Confirmed decisions

**State:** FROZEN
**Decision owner:** repository owner (EricArcha)
**Source review:** 2026-10-25 review of Codex-Copilot follow-ups (items #6–#10)
**Discover route:** built-in Cross-Agent Delivery Discover procedure; questions asked in a Claude Code session before the skill was formally loaded, then recorded here when Plan invoked `cross-agent-delivery`. Companion skills: grilling `not required`, domain-modeling `not required` (no terminology or module-boundary change).

Planning that implements these decisions: [stage s01](../implementation/stages/s01-review-followups/README.md).

## D-01 Final-review slot per run (follow-up #6)

- **Question:** Green runs have two child slots. Docs say "one exploration + one final review"; code (`execution.py` → `delegation._allow_role`, `child_consumed`) lets the second slot dispatch a second, fresh reviewer.
- **Evidence:** `count` is the run-wide child total, so `count <= 1` / `count < 2` admit final→final. `SKILL.md` "Recheck only findings and affected paths after fixes" relies on a follow-up of the reviewer session, which also consumes a slot.
- **Confirmed answer (2026-10-26):** one final-review session per run. After a final-review-phase child exists in the run, a new (non-follow-up) final-review dispatch is denied; a follow-up of that same reviewer session remains allowed within the existing cumulative budget. A bounded user grant may still authorize an extra reviewer.
- **Rejected:** strict single review call (would forbid the documented recheck); keeping the current code (allows two independent reviewers, contradicting docs).
- **Consequences:** stricter delegation policy; compatibility note required. Affects S01-REQ-1.

## D-02 Single-window thresholds (follow-up #7) — superseded by D-07

> D-07 replaces the thresholds below with per-window durations. Red behavior is unchanged. The original decision is kept for history.

- **Question:** `routing.band_for_remaining` uses 60/30/10 for a single quota window; the routing reference documented only the two-window 50/35 rule.
- **Confirmed answer (2026-10-26):** document the existing 60/30/10 single-window behavior; do not change thresholds. Add a test that keeps code and documentation aligned.
- **Rejected:** unifying thresholds (silently changes bands for single-window plans).
- **Consequences:** documentation only. Affects S01-REQ-2.

## D-03 Implicit invocation policy (follow-up #9)

> 1.4.0 supersedes the default below for new copy installations. Existing installation choices are preserved, and symlink installations keep explicit invocation. See [the current compatibility contract](../compatibility.md#user-data-and-upgrades).

- **Question:** `skill/codex-copilot/agents/openai.yaml` sets `allow_implicit_invocation: true`; an implicit trigger creates run state and reads quota, which can waste the allowance the skill exists to protect.
- **Evidence:** Codex reads this policy only from `agents/openai.yaml` (default `true`). User config `[[skills.config]] enabled = false` disables a skill entirely; there is no user-level "explicit only" override yet (openai/codex issues #36248, #40874, open). Issue #40600 reports that `false` may also block explicit `$skill` outside the TUI; not reproduced locally (`codex debug prompt-input` does not expand `$skill` for any skill on codex-cli 0.160.1).
- **Confirmed answer (2026-10-26):** repository default becomes `false`. The installer gains `--implicit-invocation on|off` (default `off`) that writes the installed copy's policy, records the choice in the manifest, preserves it on upgrade, and reports it in `doctor --json`. Users must get clear guidance on what the setting does, why it is off by default, the cost of turning it on, and how to change or check it (CLI output, installation reference, both READMEs).
- **Rejected:** only flipping to `false` (no user choice); keeping `true` with an opt-out (misfire risk stays with default users).
- **Consequences:** installed-artifact and managed-setting change; L3 independent final review and compatibility note required. Explicit invocation in Codex Desktop must be verified manually. Affects S01-REQ-4.

## D-04 Model ID duplication (follow-up #10)

- **Question:** model IDs appear in `agents/*.toml`, `delegation.py`, `config_policy.py`, the routing reference and other sources; AGENTS.md requires explicit, validated model/effort policy.
- **Confirmed answer (2026-10-26):** keep the explicit copies; add a consistency test that fails and names the drifting source.
- **Rejected:** a single generated source (larger change to agent configuration).
- **Consequences:** test only. Affects S01-REQ-5.

## D-05 Non-decisions recorded for scope

- Follow-up #8 (split `SKILL.md` Start step 2) needs no decision: restructure only, no rule change. S01-REQ-3.
- CHANGELOG `[Unreleased]` calls 1.0.0 "published" after the Release was withdrawn to draft; reword. S01-REQ-6.

## D-06 Product boundary: plan files plus few hard checks (2.0, 2026-12-15)

- **Question:** 1.x grew an execution ledger, measurement, metrics, trace and
  release checks to enforce budgets. The session logs (see
  [verification](../verification.md)) show the rules cost more than they saved.
- **Confirmed answer:** the product is the Skill plus a thin CLI. The workflow
  is driven by task files; only two things are enforced in code: quota hard
  stops and the installer's transactional, rollback-safe managed installation.
  `AGENTS.md` records the same boundary.
- **Rejected:** keeping optional measurement or a ledger "just in case".
- **Consequences:** `execution.py`, `delegation.py`, `measurement.py`,
  `metrics.py`, `release_identity.py` and their commands and roles are gone.
  Dispatch and quota logging live in `plan.md`.

## D-07 Per-window quota thresholds, superseding D-02 (2026-12-15)

- **Question:** D-02 documented 60/30/10 for a single window while the
  two-window rule was 50/35. A five-hour window and a weekly window do not
  grant capacity at the same rate.
- **Confirmed answer:** classify each window by its own duration. Five-hour
  windows use 50/30, weekly windows use 35/20, and any window below 10 is
  critical. An unknown duration is read as five hours. The user-facing label
  is enough/tight/stop. Red keeps its previous runtime behavior.
- **Supersedes:** D-02. History above is kept.
- **Consequences:** `routing.WINDOW_THRESHOLDS` and `band_for_windows` take
  per-window durations; tests cover both window lengths and the boundaries.

## D-08 Task-file form (2026-12-15)

- **Question:** the official Plan mode does not write files, and one long
  conversation mixed planning, implementation and release work.
- **Confirmed answer:** one form only. Location is `.codex-copilot/tasks/<id>/`.
  A light task has `plan.md`; a heavy task has `spec.md` plus `plan.md`. Only
  the main agent writes them. The spec is frozen after the user confirms it;
  later changes are recorded in the plan's decision log. Children receive only
  their own steps and acceptance commands; the reviewer also receives the
  frozen spec and candidate hash. On acceptance both files move together to
  `tasks/archive/`.
- **Rejected:** the single-file variant, external locations, reusing an
  existing document.
- **Consequences:** `references/task-files.md` holds the templates and rules;
  the reference documents that described other forms are deleted.

## D-09 Review-model switch (2026-12-15)

- **Question:** `launch` and `default-model` tried to steer the parent chat's
  model, which Copilot cannot control. Review routing did need a user choice.
- **Confirmed answer:** replace `profile`/`launch`/`default-model` with one
  preference, `codex-copilot set review-model auto|sol|astra`, stored in
  `settings.json`. `auto` uses Astra on Pro plans and Sol on other plans.
  `status --json` returns `plan_class`, `review_model` and the concrete
  `review_roles`.
- **Consequences:** `profile.json` is migrated once and kept; the Astra roles
  `copilot_astra_reviewer` and `copilot_astra_final_reviewer` are added,
  replacing the four retired roles. Astra needs Codex CLI 0.177.1+.
