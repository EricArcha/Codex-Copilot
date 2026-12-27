# Install, upgrade, diagnose, uninstall

Requires Python 3.11+ on Windows, macOS or Linux; the default npm route also needs Node.js 18+. Child-agent orchestration needs Codex Desktop. Install only when the user asks.

## Install or upgrade

Default: run the npm package. Preview first, then install, then verify:

```bash
npx codex-copilot@latest install --dry-run
npx codex-copilot@latest install
~/.local/bin/codex-copilot doctor --json
```

npx copies from cache, refuses `--mode symlink` and reports `source_state` `unknown`. For a specific commit or without Node.js, clone `https://github.com/EricArcha/Codex-Copilot.git`, select a verified commit on `main` and run `./bin/codex-copilot install`. Preserve existing work. Clean checkout installs record their revision in `doctor`.

Windows PowerShell: `& "$HOME\.local\bin\codex-copilot.cmd"` (checkout: `.\bin\codex-copilot.cmd`). Install places three Skills and five roles. Copy mode needs no administrator rights. `install --yes` confirms a reviewed plan. Repeating the same install reports no changes. Open a fresh chat to reload Skills.

Upgrading from 1.x: finish or abandon old managed 1.x runs first. They cannot continue under 2.0. `execution.sqlite3` stays on disk, untouched. Retired roles are removed unless you edited them; edited files are kept with a notice. Unknown Skill content or duplicate registrations block installation: examine and back up, never delete blindly.

Review model: `codex-copilot set review-model auto|sol|astra`. With `auto`, Plus, Pro variants and Business (`business`) use Astra. Other or unknown plans use Sol. Explicit choices apply to the verified current account. Reapply old global choices per account. Use auto to clear the current override. Astra needs Codex CLI 0.177.1 or newer.

## Diagnose

Update all clients sharing the state directory together. Successful quota recording migrates recognized v0 quota databases to v2. Old 2.0.0 readers reject v2. Preserve a blocked database for diagnosis. A preference migration warning on stderr can accompany valid quota JSON.

Verify dispatch capabilities per §4. Unrelated PATH CLI warnings do not invalidate installation.

Inspect `installation_state` (`complete`, `incomplete`, `skill-only`), `checks` and `config_checks` with `codex-copilot doctor --skip-quota --json`. Report failing keys. Desktop and PATH CLI catalogs (`codex debug models`) can differ. `codex-copilot status --refresh --json` should show app-server quota windows. Failure returns band `unknown`.

## PATH

Install does not change PATH. The default bin directory is `~/.local/bin`. On Windows, add it for the session with `$env:PATH = "$HOME\.local\bin;$env:PATH"`, or pass `--add-to-path` at install to add an owned user-PATH entry. On macOS and Linux, edit your shell profile yourself. A custom `CODEX_COPILOT_BIN_DIR` replaces the default.

## Uninstall

```bash
codex-copilot uninstall --dry-run
codex-copilot uninstall
```

Uninstall restores a setting only if it still holds the installed value. Files you modified are kept with a recovery manifest in `~/.codex-copilot` (or `CODEX_COPILOT_STATE_DIR`); keep that directory until recovery finishes. If the launcher is missing, run `npx codex-copilot@latest uninstall` or the same subcommand from a fresh checkout. Deleting the Skill by hand does not restore managed settings.

## Troubleshooting

- CLI not found: run the launcher by full path; `doctor` does not need PATH.
- Skills missing in the picker: verify files with `doctor`, then open a fresh chat or reload Desktop.
- Locked file during rollback: report the recovery location and stop further install attempts until resolved.
- Never replace a whole Codex configuration to fix a diagnostic.
