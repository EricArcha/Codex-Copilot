# Changelog

Changes on `main` are grouped by date, newest first. The commit identifies the
exact source snapshot. Each product delivery records its version.

## [3.0.3] - 2027-01-01

- Add a copyable Codex prompt to legacy upgrade notices. Codex explains
  the options and waits for a separate choice before any manual edit.
  The installer continues to leave global settings untouched.

## [3.0.2] - 2027-01-01

- Restore missing upgrade guidance for settings left by pre-2.9 installs,
  including upgrades through 3.0.1. Review it again with `codex-copilot doctor`.
  No settings are written or restored.

## [3.0.1] - 2026-12-31

- Compare equivalent actions across full screens, preserve justified differences
  and distinguish captured states from tested flows. Trace UI callbacks and
  affected screens in engineering review. Review triggers and budgets are unchanged.

## [3.0.0] - 2026-12-28

- Replace `copilot_terra_worker` with `copilot_worker`. Finish active
  assignments before upgrading. New isolated assignments explicitly select
  Astra High or, for low-risk repetition, Terra High.
- Expose conditional worker options in status and check both models in doctor.
  Workers run focused tests. Main keeps integration and final verification.
  Group confirmed related fixes and recheck each original finding.
  Preserve review roles, budgets, quota rules and user settings.

## [2.9.0] - 2026-12-28

- Stop managing Codex global settings. Install, upgrade, repair and uninstall
  leave config.toml untouched, including values set by previous releases.
  Keep any existing choices or change them in Codex. Doctor still reports
  invalid TOML without enforcing model, effort or speed choices.
- Copilot's role files, routing, call limits and review policy stay unchanged.

## [2.8.1] - 2026-12-28

- Leave Codex subagent concurrency to the user. Installation and upgrade
  preserve the current limit or its absence. Doctor no longer requires 3.
  Uninstall ignores historical values for this setting. Task budgets,
  model routing and review rules are unchanged.

## [2.8.0] - 2026-12-28

- Test an uncertain user path before broad work. Reconsider repeated fixes
  and report goal fit and engineering quality in the same review.
- Read long plans safely, support explicit linked-worktree handoffs and
  validate v1 acceptance records before archival. Legacy plans still work.
- Preserve concurrent edits and adoption recovery details, repair executable
  launchers, share bootstrap code and avoid a redundant distribution copy.
- Include force-staged ignored additions in review snapshots and align
  quota guidance with the existing consent rules.

## [2.7.1] - 2026-12-27

- Restore a single closeout suggestion when cleaning up known temporary
  files from this task would help. Explain their location, purpose, the
  impact of removal and what rebuilding would require. Moving or deleting
  files still requires separate approval.

## [2.7.0] - 2026-12-27

- Check plans and delivered work against the original request and approved
  changes. Reuse existing behavior where it meets the need. Ask the same
  questions in the existing review, without extra calls.
- Suggest a new chat when a switch would help and work can resume safely.
  Only an explicit handoff selects the task.
- Reuse temporary outputs when appropriate and keep evidence needed for
  rollback, diagnosis and retesting. Archiving a task grants no cleanup rights.

## [2.6.0] - 2026-12-27

- Let an explicit handoff select the next task across chats. Keep progress
  in its plan and prefer current plans over older handoff notes.
- Skip closed plans during discovery and archive the whole task directory.
  Preserve unrelated handoffs and distinguish cancellation from acceptance.

## [2.5.0] - 2026-12-26

- Offer dual design review for substantial visual and user-task risks. Require
  explicit selection and explain added calls. Default budgets stay unchanged.
- Separate visual and experience judgments, merge related findings and recheck
  affected scopes in the original sessions.

## [2.4.1] - 2026-12-26

- Check affected UI in the rendered result even without a design checkpoint.
  Keep independent review opt-in and preserve existing call limits.
- Compare key tasks with approved designs and reference products. Reviewers
  select risky states, flag material visual defects and report evidence gaps.

## [2.4.0] - 2026-12-25

- Add optional independent design review with separate evidence, verdicts and
  calls. Default engineering review and its call limits stay unchanged.
- Keep detailed plans and checks in task files. Summarize them in chat unless
  the user asks for details.

## [2.3.1] - 2026-12-24

- Check Git history and pending work at kickoff. Plan local commits alongside
  acceptance checks, ask once when permission is missing and report outstanding
  changes at handoff. Push and release still require separate authorization.
- Allow review snapshots before the first commit without changing the real index.

## [2.3.0] - 2026-12-23

### Account switching

- Check quota live so a recent success from another account cannot authorize work.
  Keep known restrictions when a refresh fails.
- Save review choices per account. Old global choices remain on disk but no longer
  apply. Run `codex-copilot set review-model sol` or `astra` again for each account
  that needs an override. The command requires a live identity check.

### Quota, review and handoff

- Scope low-quota consent to the current task and preserve hard stops.
- Default Plus and Business to Astra reviews alongside Pro.
- Recheck independent review requirements when scope changes and before acceptance.
- Preserve completed work and name the owner of each outstanding check at handoff.

## [2.2.1] - 2026-12-19

### Added

- Add an opt-in shareable doctor summary and privacy scans for staged changes and npm packages.

### Changed

- Remove local paths and internal identifiers from public records, keep task files local,
  and retain audio credits without generation timestamps or track identifiers.

## [2.2.0] - 2026-12-19

### Changed

- Classify development by behavior, design decisions and actual
  risk. Check each authorized delivery action separately.
- Use a short plan and main-thread implementation by default for bounded L1
  work. Reserve independent review for shared logic, released regressions,
  compatibility risks, critical startup or installation paths, and user or
  project requirements. L2 and L3 retain frozen specs and independent review.
- Count actual child calls. Preserve budget, review obligations and applicable
  evidence through level changes and handoffs. Reuse confirmed decisions.
- Target macOS for new development and acceptance after the 2.1.1
  cross-platform baseline. Existing launchers and regression tests remain.

## [2.1.1] - 2026-12-15

### Fixed

- Find a suitable Python when invoking the installed CLI directly, including
  fallback candidates on POSIX and Windows.
- Include npm launcher and package metadata in committed product checks.

## [2.1.0] - 2026-12-15

### Added

- Install with `npx codex-copilot@latest install`, now the default in both
  READMEs. A Node launcher finds Python 3.11+ and runs the full installer,
  which copies the product out of the npm cache; npx refuses symlink mode.
  `package.json` must match `VERSION`, and a `v<VERSION>` tag publishes to
  npm through trusted publishing. Git checkout installs still work.

### Changed

- Preserve overlapping quota limits separately in quota database v2. Update
  all copies sharing the database. Previous 2.0.0 readers reject v2.
- Apply five-hour thresholds when duration is missing. Return quota JSON even
  when legacy preference migration cannot write, preserving unknown settings.
- Restore only still-owned settings on direct and post-upgrade uninstall,
  protect concurrent configuration edits on rollback, and recognize the
  Windows launcher's declared checkout line endings.
- Stop on failed candidate snapshots, verify role capability before dispatch,
  and continue fixes in the original writer and reviewer sessions.

## [2.0.0] - 2026-12-15

### Added

- Plan and Handoff shortcuts, project task files and discovery from those
  files. A light task writes `plan.md`; a heavy task writes a frozen
  `spec.md` plus `plan.md` under `.codex-copilot/tasks/<id>/` and archives
  both together when accepted.
- Five managed roles: Luna High scout, Terra High writer, Sol High reviewer,
  Astra Medium reviewer and Astra High final reviewer. `set review-model`
  chooses auto, Sol or Astra; auto uses Astra on Pro plans and Sol elsewhere.
- `status --json` reports `plan_class`, `review_model` and the `review_roles`
  the workflow must dispatch, so the Skill does not infer them.

### Changed

- Classify each quota window by its own duration: five-hour 50/30, weekly
  35/20, and below 10 stops. The user-facing label is enough, tight or stop;
  red keeps its previous runtime behavior. An unknown duration reads as
  five hours.
- Verify installed model and effort pairs. Report the product version and
  installation provenance separately.
- The installer keeps a retired role file the user edited and reports it,
  instead of aborting the upgrade; retired config keys move to
  `retired_config_changes` and are restored on uninstall unless you changed
  them afterwards. It no longer manages `features.multi_agent`, so an upgrade
  leaves that key as it is until uninstall restores what Copilot changed.

### Fixed

- Invalidate stale quota cache entries across readers, preserve account
  restrictions and reconcile overlapping Codex windows.
- Preserve status diagnostics across permission changes.

### Removed

- Commands `launch`, `default-model`, `profile`, `run`, `grant`, `model exec`,
  `measure`, `metrics`, `trace`, `release-check` and `_delegate`, together
  with the execution ledger, measurement, metrics and trace.
- Roles `copilot_planner`, `copilot_investigator`, `copilot_worker` and
  `copilot_final_reviewer`.
- Reference documents `routing.md`, `execution.md`, `context.md`, `quota.md`,
  `metrics.md` and `installation.md`; `install.md` and `task-files.md` replace
  them.

### Upgrade

- Finish or abandon any running 1.x managed run first; 2.0 cannot continue it.
  `~/.codex-copilot/execution.sqlite3` stays on disk, untouched and unused.
- `profile.json` migrates once to `settings.json` (`premium` → astra,
  `conservative` → sol, `balanced` → auto); the old file is kept.
- Keep installer schema 2. Install and uninstall remain transactional and
  restore only settings still holding the installed value.
- The GPT-6.3 Astra roles need Codex CLI 0.177.1+ with a ChatGPT login.

## 2026-12-14

- Keep the active user operation and first open acceptance check through
  handoffs. Count each baseline requirement once. Finish existing candidates
  before unrelated research.
- Respect ordinary usage permission and account limits. Optional Desktop
  Persistent advice uses actual capacity and model support. Profiles stay fixed.
- Opt into a shared pre-review recovery for heavy Terra work or a bounded L1
  repair and recheck. Only new contracts use execution row format 2. Older
  clients refuse those rows. Preserve the local quota access database on rollback.

- Install from verified commits on `main`. The bilingual quick start now covers
  installation, a local health check and a first read-only plan. Source checks
  run on pull requests and pushes to `main`.
- Install two explicitly selectable Skills, `codex-copilot-plan` and
  `codex-copilot-handoff`, alongside `codex-copilot`. Existing plan, handoff
  and resume prompts still work. The first activation checks project-local
  handoff records for context without inheriting instructions or run authority.

- Use GPT-6.3 Astra for the Premium Green L3 recommendation and Premium L3
  High review. Check the PATH model catalog against the fixed policy before
  new dispatches, model calls and launches. Doctor reports per-role support.
  Previewing a launch leaves the selected profile unchanged.
- Budget an optional engineering repair before the first heavy review with
  `--engineering-rework`. Keep the original writer and the separate review round.
- Resume eligible Desktop steps after a verified live rollover of the limiting
  quota windows. Retain the historical band, receipts and original call cap.

## 2026-12-13

- Link requirements, steps, acceptance checks and review findings. Compare the
  frozen candidate at the start and end of review. The local Git helper declines
  tracked clean/process filters and submodules. Save requested in-tree review
  and handoff notes after acceptance, tied to the candidate they describe.

## 2026-12-04

- Recover a verified Desktop candidate's remaining reserved independent review
  after a fresh eligible quota window, while retaining the run's historical band
  and consumed calls. An optional project hook gates covered actions while that
  candidate awaits review.
- Draft a Plan + Spec in Desktop with `$codex-copilot plan <scope>`. Later
  implementation can reuse the draft through the existing heavy planning gate.
- Resume long Desktop tasks from the first unfinished acceptance condition.
  Checkpoint an unchanged blocker and return to the original delivery when it clears.

## 2026-12-03

- Budget one round of heavy Desktop rework at kickoff. The original writer
  addresses the first review's findings, reruns engineering checks and returns
  the candidate to the original reviewer in the same run. Existing budgets
  and receipts remain durable.

## 2026-11-29

- Clarify that bounded changes to accepted inputs, outputs or error behavior
  require at least L1 routing, including single-file fixes and samples.

## [1.4.0] - 2026-11-28

- Enable automatic invocation for new copy installations and classify tasks
  before opening a quota-aware run. Preserve existing invocation preferences.
- Route bounded L1 implementation to Terra High by default. Reserve a Yellow
  second call only for the required independent Sol High review. Pin Luna High
  for focused read-only exploration.
- Require an accepted independent Sol High Plan + Spec and a reserved final
  reviewer for heavy Desktop work. Allow a third Green slot for a bounded Terra
  writer. Keep required review and consumed calls when the scope changes.
- Record parent verification and independent review separately, including bound
  planning and review sessions. Existing run records remain readable.

## [1.3.4] - 2026-11-19

- Show reload guidance only after changes that affect Desktop agents or Skill
  invocation. Keep installation previews and unchanged installs free of
  restart prompts.
- Continue an authorized upgrade delivery through reviewed merge, branch
  cleanup and local synchronization while preserving the selected model.
- Reuse post-restart Desktop chat evidence during acceptance and request
  a restart only for an outstanding check that requires a reload.

## [1.3.3] - 2026-11-19

- Ask for separate consent in Desktop chat after installation or upgrade,
  and apply only the model recommendation shown in that chat.

## [1.3.2] - 2026-11-19

- Offer the current routine-development model and reasoning recommendation as
  the default for new chats after installation or upgrade.
  Keep the current default unless the user separately answers yes or passes
  `--set-default-model`. Unattended `--yes` applies only to installation.

## [1.3.1] - 2026-11-19

- Fix quota cache writes when two quota commands finish at the same time.
- Check installation separately from live quota at Skill startup and use the
  host's command-specific permission flow directly in a known network-disabled shell.
- Restore automatic migration of the legacy GPT-6.1 Sol default for new Desktop
  chats through the installer preview, with CLI catalog validation and safe uninstall.

## [1.3.0] - 2026-11-18

- Update everyday development, diagnosis, review and the isolated data plane to
  GPT-6.2 Sol; update the explicit Premium L3 route to GPT-6.2 Astra. Keep Terra
  for bounded fixes/visual work and Luna for focused read-only exploration.
- Validate exact model/effort pins across runtime and managed agents; retain
  quota thresholds, role/phase limits, single-writer ownership and call budgets.
  Inspect the executing CLI catalog; older PATH clients can lag Desktop.
- Preserve existing schemas/history on upgrade. Old-model sessions stay readable
  but cannot resume or replay through the new policy; checkpoint them before
  upgrading. No silent substitution or budget reset is provided.
- Verify managed upgrade from the immutable 1.2.0 source snapshot, preserving
  user settings, measurement and history; reject drift and test rollback.


- Fix managed TOML insertion across array-table boundaries such as
  `[[skills.config]]`; verify requested values before accepting an edit and
  preserve unrelated Skill registrations.
- Make configuration-drift diagnostics name blocking settings and explain the
  authorized repair path; distinguish intact artifacts and quota recovery from
  repaired installation. Add regression coverage for missing agent defaults,
  non-mutating preview, safe repair and repeat-install idempotence.

- Sort bilingual README milestones newest-first, add recent implementation
  milestones, place language-switch badges beside the other header badges and
  require a milestone check for future project updates.

## [1.2.0] - 2026-10-29

- Recommend GPT-6.1 Terra for Green/Yellow L0 parent work; retain Conservative
  Green Low effort, Red Luna, Unknown Sol and Critical pause behavior.
- Add a managed GPT-6.1 Terra Medium worker restricted to bounded L1
  implementation, including development-related visual/UI fixes. Sol remains
  the complex implementation and independent review tier; Astra remains Premium L3.
- Share the writer slot across Sol and Terra workers, including unknown outcomes
  and scoped grants. Preserve cumulative budgets, review reserves, pinned follow-ups,
  existing schemas and the fixed isolated Sol data plane.
- Update model guidance against official documentation on 2026-10-29. Parent
  recommendations do not automatically change the active Desktop chat model;
  using the new role requires a managed upgrade, Terra access and a Desktop restart.
- Verify upgrade from the immutable 1.1.0 source snapshot, including new-agent
  conflicts, rollback, retained preferences/history, repeat-install and uninstall.

- Fix implicit-invocation setting changes through the installed launcher; update
  only the installed policy and manifest transactionally while retaining the
  source-checkout requirement for distribution upgrades.

- Withdraw the public 1.0.0 GitHub Release to draft at the owner's request; retain the source version and tag, and correct README release claims.

- Add source-history milestones to both README files and complete the project introduction demo.

- Align README release entry points and Skill-only/full-install capability boundaries.
- Expand installation acceptance and quota-permission guidance for the 1.0.0 workflow.
- Limit each run to one fresh final-review session without a bounded user grant;
  rechecks follow up the same reviewer session within the cumulative budget.
- Document the existing 60/30/10 single-window quota thresholds.
- Default implicit Skill invocation to off; add `install --implicit-invocation on|off`,
  preserve the recorded choice on upgrade, and report it in `doctor --json`.
  Legacy installs switch to off with a notice unless explicitly enabled; enabling
  implicit invocation requires copy mode.

## [1.1.0] - 2026-10-07

- Replace bare internal delegation overrides with scoped, expiring user-declared
  grants; role, phase, model/effort, safe configuration and writer constraints
  remain binding. Native follow-ups retain their original session role.
- Store cumulative authorization in a transactional SQLite execution ledger,
  separate from rotating, best-effort metrics. Failed and interrupted attempts
  remain consumed; duplicate request IDs cannot launch another model turn.
- Add explicit run budgets, closing reserves, legacy recovery confirmation and
  bounded offline/smoke/pilot/batch evidence checkpoints. Engineering success
  alone cannot complete a comparison with missing effect acceptance.
- Distinguish native non-fatal CLI notice items from tool activity and terminal
  errors; suppress experimental-feature notices in the managed invocation only.
- Add a fixed, isolated `model exec` data-plane entry point and project-local Git
  identity check. Results belong to callers; prompts and raw receipts never enter
  Copilot execution state or metrics.
- Offer an explicit account-observation guard without enabling measurement or
  polling. Bulk calls reuse only the recent trusted quota cache; unavailable
  quota blocks bulk expansion. Strictest-band and cumulative limits survive resets.
- Existing public CLI/JSON meanings remain; internal `_delegate` callers must
  begin a run, provide a request UUID and replace `--override` with `--grant-id`.
  Older traces remain display-only legacy declarations. No automatic migration,
  installation, privilege escalation or global configuration changes.

## [1.0.1] - 2026-10-05

- Preserve service-tier preferences on install, upgrade and uninstall; retire old
  tier ownership records without losing their history or backups.
- Separate installation integrity, required configuration and runtime availability
  in doctor, with per-key impacts and independent PATH warnings.
- Verify required manifest coverage and symlinked agent instruction content.
- Require safe settings and unchanged managed agent artifacts before delegation;
  quota overrides cannot bypass these checks.
- Preserve quota results and diagnostics when closing an exited App Server input
  raises a broken-pipe error; always close the remaining output pipes.
- Wait for App Server initialization before reading quota; report failure phase,
  natural exit code, cache state and live-read/availability separately.
- Keep command-scoped host approval, bounded child cleanup and 60-second successful
  cache fallback. No automatic escalation, additional quota polling or telemetry.

## [1.0.0] - 2026-10-02

- Establish a stable CLI, JSON, installation and persistent-data contract.
- Classify quota permission/state initialization, process, login, protocol and
  timeout failures without persisting raw child output or secrets.
- Preserve successfully read live quota when its cache cannot be written.
- Define command-scoped host-approved execution for Desktop sandbox restrictions;
  unknown routing remains a temporary failure mode, not the expected happy path.
- Add release metadata checks, tag verification and release/contribution governance.
- Fence document ownership, runtime responsibilities, trust sources and installed
  artifacts; exclude repository-root non-product files from installations and
  reject uncommitted/untracked product-tree content during tag validation.
- Verify upgrades from immutable 0.1.0 and 0.1.1 source snapshots.

## [0.1.1] - 2026-10-02

- Add native Windows support and safe cross-platform installation.
- Improve App Server pipe handling, timeout and process-tree cleanup.
- Add cross-platform CI and installation/upgrade verification.

## [0.1.0] - 2026-09-05

- Introduce quota-aware Codex orchestration, managed roles and installation.
- Subsequent unversioned updates through September add guided safe installation,
  optional allowance measurement and GPT-6 family routing, including GPT-6.1 Sol.
