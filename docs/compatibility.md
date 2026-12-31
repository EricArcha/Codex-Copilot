# Compatibility contract — 2.0.0

This contract covers 2.0.0 and later 2.x versions. Requirements that 2.0
retired are listed at the end; their history remains in the changelog and in
earlier versions of this file.

## Supported environment

- Through 2.1.1, Codex-Copilot supports macOS, Windows and Linux. The
  2.1.1 test matrix covers Python 3.11–3.14 on all three platforms.
- After 2.1.1, macOS is the sole target for new development and release
  validation. Windows and Linux adaptation is paused. Existing launchers
  remain available, but future versions may diverge on those platforms.
- Use Codex Desktop with Python 3.11+ and the standard library. Newer
  Python versions require validation.
- A Codex CLI on PATH and a ChatGPT login. The GPT-6.3 Astra roles need Codex
  CLI 0.177.1 or newer. The executing client's `codex debug models` decides
  whether a pinned model and effort are listed; missing capability stops the
  affected dispatch before it spends a call.
- The external Skill validator uses PyYAML. It is not a product dependency.
- The npm package `codex-copilot` (since 2.1.0) needs Node.js 18+ only to start the
  installer through `npx`; the installed product runs on Python alone.

## Stable interfaces

- Public commands: `install`, `uninstall`, `doctor`, `status` and
  `set review-model`. `--version` prints the product version. JSON output is
  available through `--json`; clients ignore unknown fields.
- `doctor --skip-quota --json` reports `installation_state` (`complete`,
  `incomplete` or `skill-only`), `checks` and `config_checks`.
  `status --json` reports the quota windows, `band`, `band_label` (`enough`,
  `tight`, `stop` or `unknown`), `plan_class`, `review_model` and
  `review_roles`. Since 3.0, `worker_policy` describes conditional choices,
  not a dispatch. A hard stop exposes only the blocked gate. The task owner
  checks eligibility, required consent, budget and actual session settings.
  Doctor lists each available worker model under `model_catalog.roles.copilot_worker.options`
  using the PATH CLI catalog only.
- Quota diagnostics keep `error_category` and `retryable`. `retryable` means
  retry after resolving the condition, never permission to poll. A successful
  live observation stays `source=app-server` even when the cache cannot be
  written. Status always checks live, including with `--refresh`. A recent
  cached success cannot identify the active account or authorize work.
  Known restrictions survive offline reads.
- Diagnostic prose is not a parsing interface.
- Source verification compares product blobs with the checkout, accounting for
  the declared CRLF conversion of the Windows launcher. The copied distribution
  must still byte-match its source. A complete installation does not establish
  support for a particular role in Desktop. Check that client before dispatch.

## Installer, schema and rollback

- The manifest uses schema 2; schema 1 manifests remain readable. Installation
  is transactional. Failed upgrades roll back and keep recovery evidence.
- Since 2.9.0, install, repair, upgrade and uninstall never create, back up,
  change or restore Codex `config.toml`. Earlier settings stay as they are.
  Keep them or change them in Codex. On macOS, 3.0.2 uses history only for
  advice during version changes and in plain-text doctor. It compares the
  four legacy preferences to recorded writes, including retired entries.
  With empty lists it checks up to eight manifests via local transaction
  links. It never opens backed-up TOML. Missing or invalid backup links
  produce general guidance. Fresh installs need no migration.
  In 3.0.3 upgrade notices also offer a chat prompt. Only Codex, in a
  separate user-confirmed interaction, can apply the selected edits.
  Neither the prompt itself nor install --yes authorizes those edits.
  Doctor checks TOML syntax separately from installation integrity.
  Its `config_checks` array stays empty for compatibility.
- Unknown files are protected. Modified installed files are kept with a
  recovery manifest in `~/.codex-copilot` (or `CODEX_COPILOT_STATE_DIR`).
- The installer manages three Skill entries and five roles
  (`copilot_scout`, `copilot_worker`, `copilot_reviewer`,
  `copilot_astra_reviewer`, `copilot_astra_final_reviewer`). Copy and symlink
  modes and the Skill-only install remain available. Installing through npx
  always copies, because the npm cache is temporary; symlink mode needs a
  checkout.
- 3.0 retires `copilot_terra_worker`. Complete active assignments first.
  Start a fresh chat after upgrading. Never rebind a live task to the new
  role. If the original session cannot be verified, pause with its budget.
  An edited retired file is kept with a notice. A conflicting unowned or
  edited `copilot-worker.toml` blocks installation.
- Spawn `copilot_worker` without parent turns and specify both model and
  effort. Initial delegation instructions can still travel with the session.
  This does not restrict access to shared files.

## Review settings on upgrade

Old `profile.json` and global `review_model` values remain on disk but
are inactive. Reapply a choice with `codex-copilot set review-model sol`
or `astra` for each account. Both showing and changing the choice require
live account verification. If verification fails, retry after signing in.
No account preference is written on failure.

`settings.json` stores explicit choices in `review_models_by_account` keyed
by account hash. Other fields are preserved. `auto` clears only the current
override. By default Plus, Pro variants and Business (`business`) select
Astra, other plans select Sol. Use `status --json` for the actual roles.
Offline diagnostics cannot select an account override.

## Quota database upgrade

The first successful observation migrates a recognized v0 quota-access.sqlite3
in one transaction to user_version 2. The restrictions key is (scope, hold).
Each known denial survives until a comparable observation for that account
explicitly clears that particular reason. Missing duration can inform a band
but cannot prove that a restriction has cleared. The migration cannot recover
evidence already lost by an earlier writer.

The experimental v1 format and unknown formats remain untouched. Migration
failure rolls back and blocks use of stale positive observations. Keep the
database for diagnosis. Older 2.0.0 clients reject v2, so update all clients
sharing a state directory. This version number is independent of the installer
manifest and the retired execution ledger.

## Quota thresholds

Each usage window is classified by its own duration: a five-hour window uses
50/30, a weekly window uses 35/20, and below 10 is critical. Unknown durations use five hours.
The JSON label `stop` covers red and critical. First check hard limits and
`ordinary_usage_blocked`, which always stop work. Otherwise the Skill uses
`band` for task consent in red and separate critical consent (Skill §2).

## Trust and data boundaries

CLI reads App Server quota itself; caller-reported bands cannot authorize a
child. Raw stderr, account secrets, paths and prompts never enter persisted
diagnostics. Reset credits are never suggested or redeemed by the Skill.
Copied installations contain only `src`, `skill`, `agents`, `bin` and
`VERSION`.

## Retired in 2.0

- Commands: `launch`, `default-model`, `profile`, `run`, `grant`,
  `model exec`, `measure`, `metrics`, `trace`, `release-check` and the hidden
  `_delegate`. The execution ledger, measurement, metrics and trace are gone.
- Roles: `copilot_planner`, `copilot_investigator`, `copilot_worker` and
  `copilot_final_reviewer`.
- `~/.codex-copilot/execution.sqlite3` stays on disk, untouched and unused.
  A 1.x run cannot continue, resume or be granted budget under 2.0; finish or
  abandon it before upgrading.
- The 1.x run, resume, grant, batch (`model exec`), default-model and
  measurement interfaces are no longer supported. Downgrades are not
  supported; recovery uses installer backups and journals, not overwriting
  user data.
