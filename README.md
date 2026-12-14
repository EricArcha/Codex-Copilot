# Codex-Copilot

[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?logo=openai&logoColor=white)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License](https://img.shields.io/badge/License-MIT-f59e0b)](LICENSE)
[![简体中文](https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2563eb)](README.zh-CN.md)

**Plan, implement and review changes in Codex Desktop.** For a small fix, Copilot keeps one writer. For a larger change, it connects requirements to tests, reserves time for independent review and records where to resume if work stops.

**Source 1.4.0 plus [unreleased changes](CHANGELOG.md#unreleased)** · [Published releases](https://github.com/EricArcha/Codex-Copilot/releases) · [Compatibility](docs/compatibility.md)

## Start in Desktop

Search for `codex-copilot` in the Desktop Skill picker after full installation. Three entries share the same workflow.

| Entry | Purpose | Example |
| --- | --- | --- |
| `@codex-copilot` | Implement, diagnose, verify or review | `@codex-copilot Fix duplicate CSV headers and add a regression test.` |
| `@codex-copilot-plan` | Plan and specify acceptance before implementation | `@codex-copilot-plan Design resumable imports.` |
| `@codex-copilot-handoff` | Capture decisions, evidence and unfinished checks | `@codex-copilot-handoff Save a project handoff for the next chat.` |

**Start a new project chat without a resume phrase.** On first use of any entry in that chat, Copilot [checks for handoffs](skill/codex-copilot/references/context.md#first-use-in-a-project). It reads a single record as background and checks relevant facts against the current code. With multiple records, it lists paths and asks only if the selection matters. The current request controls the task. Authority and budgets stay in the original thread. Opening the app or an empty chat alone does not run the check.

Handoffs stay in chat by default. Ask to save a record for discovery in another chat. Supported paths are `handoff.md` at the project root, `.codex-copilot/handoff.md` and `.codex-copilot/tasks/<task-id>/handoff.md`. Uppercase `HANDOFF.md` also works. Check Git visibility before saving.

Keep using `@codex-copilot plan`, `@codex-copilot handoff` or `@codex-copilot resume` if preferred. Clients using `$` still accept `$codex-copilot plan`, `$codex-copilot handoff` and `$codex-copilot resume`. Only the main entry follows the automatic invocation preference, enabled for new copy installs. Both shortcuts require explicit selection. Ordinary questions and eligible micro-edits skip quota and run setup.

## Install or upgrade

The full installation includes three Skill entries, eight managed roles and the CLI. Use Python 3.11+, Codex CLI 0.147.0+ on PATH and a ChatGPT login. Terra needs CLI 0.159.0+ and account access. Each route also checks the required model and effort. Choose a reviewed source revision for the features below. Older tags have their own command sets.

For a new checkout, run these commands once.

```bash
git clone https://github.com/EricArcha/Codex-Copilot.git
cd Codex-Copilot
```

For upgrades, preserve local changes and update the checkout to the intended revision first. Preview the changes, inspect the files and settings, then confirm installation.

**macOS and Linux**

```bash
./bin/codex-copilot install --dry-run
./bin/codex-copilot install
~/.local/bin/codex-copilot doctor --skip-quota --json
```

**Windows PowerShell**

```powershell
.\bin\codex-copilot.cmd install --dry-run
.\bin\codex-copilot.cmd install
& "$HOME\.local\bin\codex-copilot.cmd" doctor --skip-quota --json
```

Use the displayed launcher path if `codex-copilot` is outside PATH. Windows supports `py -3` or `python` and an optional `--add-to-path` for user PATH. By default the installer leaves PATH alone.

- **Copy** installs a snapshot. Repeat the preview and install after changing source. An upgrade preserves the recorded invocation choice. Older installations without that choice default to off.
- **Symlink** follows working-tree edits, including uncommitted ones. Use `install --mode symlink --implicit-invocation off` only with a trusted checkout. Desktop can reject linked agent files. Reload when the installer reports a changed role or invocation setting.
- **Skill only** installs the main entry alone without managed agents, CLI or settings. It lacks executable quota and dispatch checks.

```bash
npx skills add EricArcha/Codex-Copilot --skill codex-copilot -g --copy -y
```

## Terminal reference

### Check installation, models and quota

| Command | What to look for |
| --- | --- |
| `codex-copilot --version` | Compare with the checkout's `VERSION`. Unreleased changes can share a version. |
| `codex-copilot doctor --skip-quota --json` | Check `installation_state`, `implicit_invocation`, `codex_runtime` and `model_catalog` without reading quota. |
| `codex --version` and `codex debug models` | Check the terminal CLI and reasoning levels. Verify the Desktop client and loaded roles separately. |
| `codex-copilot status --json` | See both windows when available, the band and measurement preference. |
| `codex-copilot status --refresh --json` | Request one live check. Look for `source=app-server`. Avoid polling. |
| `codex-copilot doctor --json` | Include quota in the installation checks. |

A `complete` install confirms managed files and settings. In `model_catalog.roles`, `listed` reports whether the CLI lists the required model and effort. A missing catalog yields `null`. `installed_match` checks local role files against policy. If `listed=true` and `installed_match=false`, inspect the installed version and role files. Check a discrepancy in the client running the task. A missing pair stops the affected dispatch before it spends a call. See [quota diagnostics](skill/codex-copilot/references/quota.md).

### Choose a route

| Command | Effect |
| --- | --- |
| `codex-copilot profile list` · `codex-copilot profile show` | List profiles or show the active one. |
| `codex-copilot profile set balanced` | Save a profile locally. Other choices are `conservative` and `premium`. |
| `codex-copilot launch --level critical --profile premium --dry-run` | Preview CLI selection under current quota. Levels are `routine`, `complex` and `critical`. |
| `codex-copilot default-model --json` | Preview the recommendation for future chats. |
| `codex-copilot default-model --apply-plan <token> --json` | Apply only the exact separately approved preview. |
| `codex-copilot install --implicit-invocation off` | Require explicit invocation. Use `on` in copy mode to enable automatic invocation again. |

The [routing guide](skill/codex-copilot/references/routing.md) assigns focused read-only exploration to Luna High, bounded implementation to Terra 6.1 High, and independent planning and standard review to Sol 6.2 High. Sol 6.2 Medium handles ordinary work and the fixed data model. Premium Green L3 recommends Astra 6.3 Medium for the parent and Astra 6.3 High for review. These recommendations leave the current chat unchanged.

### Inspect a task

Replace `<uuid>` with the existing run ID. `status` reads account quota. `run status` reads local task state.

```text
codex-copilot run status --run-id <uuid> --json
codex-copilot trace --run <uuid> --json
codex-copilot metrics --days 30 --json
codex-copilot measure status
```

`codex-copilot trace` without `--run` selects the latest retained delegation trace. `codex-copilot measure on` enables optional local observations. `codex-copilot measure off` preserves history. Percentages can include concurrent activity. Metrics exclude prompts, code, raw project paths, secrets and command output. See [measurement and comparisons](skill/codex-copilot/references/metrics.md).

## If work stops

In the original Desktop chat, you can use `$codex-copilot resume` explicitly. Check the run ID, candidate and receipts before resuming. The following CLI templates are for operators working inside that thread. Each new run needs its own canonical UUID.

| Approved heavy workflow | Normal / maximum child calls | Flags at creation |
| --- | --- | --- |
| Terra writes, one repair after review | 3 / 5 | `--review-rework terra` |
| Terra also gets one repair for failed checks before review | 3 / 6 | `--review-rework terra --engineering-rework` |
| Parent writes, one repair after review | 2 / 3 | `--review-rework parent` |
| Parent also gets one repair before review | 2 / 3 | `--review-rework parent --engineering-rework` |

The last slot stays reserved for review. The parent uses no child call to edit. Start the six-call example only with approval and Green capacity.

```text
codex-copilot run begin --run-id <uuid> --task-level L3 --profile balanced --workflow heavy --review-rework terra --engineering-rework --normal-calls 3 --worst-calls 6 --call-limit 6 --reserve-calls 1
```

- **A test failed before review.** Record the actual result with `codex-copilot run verify --run-id <uuid> --engineering failed`. If the extra repair was approved, continue the original writer, rerun checks and record `--engineering passed` only after they pass. A second failure needs a checkpoint.
- **Quota changed.** Inspect `current_band` (latest observation), `effective_band` (historical strictest) and `route_band` (eligible route). The normal gate needs fresh live evidence that the limiting window expired and advanced. A weekly limit may still apply. No calls are refunded.
- **The run is paused.** Repeat the original `run begin` command with `--resume-consumed <stored-count>`. A run already at its cap has no remaining calls. Keep the original model, sessions and scope.

<details>
<summary>Operator commands for progress and acceptance</summary>

Use the command that matches the actual evidence at the current step.

| When | Command |
| --- | --- |
| Accept the completed independent plan | `codex-copilot run accept-plan --run-id <uuid> --evidence-id <evidence-uuid>` |
| Authorize the selected parent before editing | `codex-copilot run authorize-write --run-id <uuid>` |
| All engineering checks passed | `codex-copilot run verify --run-id <uuid> --engineering passed` |
| The original reviewer returned findings | `codex-copilot run verify --run-id <uuid> --review failed` |
| An independent reviewer returned a passing verdict | `codex-copilot run verify --run-id <uuid> --review passed` |
| Save a pause | `codex-copilot run close --run-id <uuid> --outcome paused` |
| All acceptance conditions are satisfied | `codex-copilot run close --run-id <uuid> --outcome completed` |

</details>

Use `codex-copilot run --help` for all options. The [execution guide](skill/codex-copilot/references/execution.md) covers accepting plans, parent write authorization, review receipts, closing a run, scoped grants and separate `model exec` batch work.

## Settings and removal

Installation enables multi-agent support, sets a three-thread limit and Luna High as the subagent default, and disables fast mode. It preserves the service tier. Keep the restoration records in `~/.codex-copilot`. Preview removal first.

```bash
codex-copilot uninstall --dry-run
codex-copilot uninstall
```

Uninstall restores eligible settings and preserves modified files, backups and measurement history. If the launcher is missing, use the source launcher above. See [installation and recovery](skill/codex-copilot/references/installation.md) for conflicts, custom directories and rollback.

## Contributing

Run `PYTHONPATH=src python3 -m unittest discover -s tests -v`, the [Skill validator](AGENTS.md) and `python3 scripts/check_release.py`. On PowerShell use `$env:PYTHONPATH = 'src'` and `python -m unittest discover -s tests -v`. `codex-copilot release-check --json` checks local Git identity. See [contributing](CONTRIBUTING.md), [verification](docs/verification.md) and [release policy](docs/releasing.md).

## Project demo

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">
    <img src="videos/codex-copilot-demo/exports/codex-copilot-intro.gif" width="800" alt="Codex-Copilot workflow: allowance-aware routing, bounded delegation and independent verification">
  </a>
</p>
<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4"><strong>Watch with sound · MP4</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-master.mp4">1080p · 60fps</a>
</p>
<p align="center"><sub>24 seconds. A clear route from request to evidence. The GIF preview is silent.</sub></p>

## Project milestones

Newest first. Source-version milestones are distinguished from published releases;
0.1.x were source versions, not tagged GitHub releases.

| Date | Milestone | What changed |
| --- | --- | --- |
| 2026-12-14 | [Source update for three Skill entries](CHANGELOG.md#unreleased) | Select Plan and Handoff directly and discover project handoffs on first use. |
| 2026-12-14 | [Source update for model checks and recovery](CHANGELOG.md#unreleased) | Premium GPT-6.3 Astra, an optional engineering repair and recovery when limiting windows roll over. |
| 2026-12-13 | [Source update for evidence and handoffs](CHANGELOG.md#unreleased) | Link requirements to implementation and acceptance, and compare local Git evidence across handoffs. |
| 2026-12-04 | [Source candidate for review recovery](CHANGELOG.md#unreleased) | Recover an existing reserved review after quota returns and optionally gate covered actions on the pending candidate. |
| 2026-12-04 | [Source update for planning and resuming](CHANGELOG.md#unreleased) | Draft a Plan + Spec with `$codex-copilot plan <scope>` and resume long Desktop tasks from the next unfinished acceptance condition. |
| 2026-12-03 | [Source candidate for heavy Desktop rework](CHANGELOG.md#unreleased) | One pre-budgeted repair round with the original writer and reviewer in the same run. |
| 2026-11-28 | [1.4.0 source: Desktop task routing](CHANGELOG.md#140---2026-11-28) | Automatic invocation for new copy installs, Terra implementation, and independent heavy planning and review. |
| 2026-11-19 | [1.3.4 source: Upgrade delivery](CHANGELOG.md#134---2026-11-19) | Covers merge, cleanup and local sync, with reload guidance tied to actual changes. |
| 2026-11-19 | [1.3.3 source: Desktop model confirmation](CHANGELOG.md#133---2026-11-19) | Desktop chat shows and confirms the current model recommendation after installation. |
| 2026-11-19 | [1.3.2 source: separate model choice](CHANGELOG.md#132---2026-11-19) | The installer asks before changing the default for new chats. |
| 2026-11-19 | [1.3.1 source: default model migration](CHANGELOG.md#131---2026-11-19) | Installer upgrades the legacy Sol default and concurrent quota checks can safely save their results. |
| 2026-11-18 | [1.3.0 source: GPT-6.2 routing](CHANGELOG.md#130---2026-11-18) | Sol/Astra model refresh, explicit responsibilities and unchanged permission/budget fences; not a published release. |
| 2026-10-29 | [1.2.0 release: Terra routing](https://github.com/EricArcha/Codex-Copilot/releases/tag/v1.2.0) | Task-specific Terra routing, a bounded L1 worker and shared Sol/Terra writer ownership. |
| 2026-10-27 | [Installed launcher controls](https://github.com/EricArcha/Codex-Copilot/commit/2a2366d) | Change implicit-invocation preferences transactionally through the installed launcher. |
| 2026-10-26 | [Explicit startup by default](https://github.com/EricArcha/Codex-Copilot/commit/ad61c51) | Choose implicit invocation during installation; preserve the local choice on upgrade. |
| 2026-10-26 | [Bounded final review](https://github.com/EricArcha/Codex-Copilot/commit/aade150) | One fresh final-review session per run by default; rechecks reuse it within the cumulative budget. |
| 2026-10-07 | [Bounded execution (1.1.0 source)](https://github.com/EricArcha/Codex-Copilot/pull/8) | Durable call budgets, closing reserves, scoped grants and evidence gates for batch model work. |
| 2026-10-05 | [Installation diagnostics (1.0.1 source)](https://github.com/EricArcha/Codex-Copilot/pull/7) | Preserve service-tier preferences; distinguish managed-file integrity, runtime availability and quota failures. |
| 2026-10-02 | [Source version: 1.0.0](https://github.com/EricArcha/Codex-Copilot/tree/v1.0.0) | Compatibility contract, upgrade verification and release boundaries. |
| 2026-10-02 | Native Windows support | Cross-platform installation, process handling and CI. |
| 2026-09-30 | Standard-route update | Normal development and review moved to GPT-6.1 Sol. |
| 2026-09-25 | Optional measurement | Opt-in local allowance observations and GPT-6 routing. |
| 2026-09-16 | Guided installation | Preview and confirmation for managed installation. |
| 2026-09-12 | Routing profiles | Conservative, balanced and premium routes. |
| 2026-09-07 | Delegation guardrails | Executable dispatch checks and bounded subagent work. |
| 2026-09-05 | Initial foundation | Quota-aware orchestration, managed roles and installation. |

See [CHANGELOG](CHANGELOG.md) for version details.
