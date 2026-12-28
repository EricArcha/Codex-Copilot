# Install and recovery

Install only on request. Requires Python 3.11+, Node 18+ for npm, Desktop for child agents. Preview, install, verify:

```bash
npx codex-copilot@latest install --dry-run
npx codex-copilot@latest install
~/.local/bin/codex-copilot doctor --json
```

npx copies from cache (no symlinks, unknown source revision). Without Node or for a pinned revision use a clean verified main checkout of https://github.com/EricArcha/Codex-Copilot.git and ./bin/codex-copilot instead. Windows uses bin\codex-copilot.cmd. Review before --yes. Expect three Skills, five roles and no changes on repeat. Reload in a fresh chat.

Use full paths if needed. Default bin is ~/.local/bin unless CODEX_COPILOT_BIN_DIR overrides it. Only Windows --add-to-path manages user PATH.

Finish active assignments before upgrading. Version 3 retires `copilot_terra_worker`. Never rebind old sessions. Pause if the original role cannot resume. Finish or abandon 1.x runs before upgrading. Preserve execution.sqlite3, edited files and backups. Investigate unknown content and duplicates. Upgrade shared clients together (quota database v0 migrates to v2, unreadable by 2.0.0). Preserve blocked databases. Never replace a whole configuration.

## Diagnose

Check installation_state and checks with codex-copilot doctor --skip-quota --json. The config check reports readability and TOML syntax only. config_checks stays empty for compatibility. Verify dispatch separately per §4. Inspect quota windows via codex-copilot status --refresh --json. Migration warnings may accompany valid JSON.

Use `codex-copilot set review-model auto|sol|astra` per verified account. Reapply old global choices. Auto clears overrides and selects Astra for Plus, Pro variants and Business (business), Sol otherwise. Astra needs CLI 0.177.1+.

## Uninstall

Preview codex-copilot uninstall --dry-run before uninstall. Missing launcher? Use npx codex-copilot@latest or a fresh checkout. Install, upgrade and uninstall leave Codex config.toml untouched, including earlier values. Keep modified files and the recovery manifest under ~/.codex-copilot or CODEX_COPILOT_STATE_DIR. On rollback failure report the recovery location and stop until resolved.
