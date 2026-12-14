# Codex-Copilot

[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?logo=openai&logoColor=white)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License](https://img.shields.io/badge/License-MIT-f59e0b)](LICENSE)
[![简体中文](https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2563eb)](README.zh-CN.md)

**Plan, implement and review changes in Codex Desktop.** For a small fix, Copilot keeps one writer. For a larger change, it connects requirements to tests, reserves time for independent review and records where to resume if work stops.

[Quick start](#quick-start) · [Skill entries](#start-in-desktop) · [Changelog](CHANGELOG.md) · [Compatibility](docs/compatibility.md)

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
<p align="center"><sub>24 seconds. Watch Copilot assign work and check the result. The GIF preview is silent.</sub></p>

## Quick start

Try a read-only plan in a project you know. You can see which files Copilot would change and how it would check the result before you decide to build anything.

### 1. Get the code

You'll need Git, Python 3.11+ and Codex Desktop. Sign in to the Codex CLI with ChatGPT and check that `codex --version` reports 0.147.0 or later. Run the following in a terminal or PowerShell. Already have a checkout? Open its directory and follow the [upgrade steps](#install-or-upgrade).

```bash
git clone https://github.com/EricArcha/Codex-Copilot.git
cd Codex-Copilot
```

### 2. Install and check

Choose your platform and run one line at a time. Review the files and settings shown by the first command. The second installs Copilot and the third checks the installation without reading your allowance.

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

Look for `"installation_state": "complete"` to confirm the files and settings are in place. Check the top-level `"ok": true` too. If `chatgpt_login` failed, run `codex login`, sign in with ChatGPT and repeat the last command. For other issues, see [installation troubleshooting](skill/codex-copilot/references/installation.md#identify-the-mode).

### 3. Try it in your own project

In Codex Desktop, open the project you want to work on and start a new chat. Find `codex-copilot-plan` in the Skill picker, select it and try this prompt.

```text
@codex-copilot-plan Plan a dark mode for this project. List the files to change and how to check the result. Leave the code untouched.
```

Expect a plan and acceptance criteria in chat. Once you're happy with the plan, use the main entry to request implementation. If the entry is missing, check the installation result, try a fresh chat and reload Desktop if needed.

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

## How it works

Copilot checks scope and risk first. It handles ordinary questions and eligible micro-edits directly. When delegation is needed, it checks model availability and allowance, assigns one writer and reserves capacity for required independent review. For heavy tasks it connects each requirement to implementation steps and acceptance checks. If work pauses, [check the original task](#if-work-stops) before continuing.

For a multi-stage product, Copilot keeps all agreed requirements in view and
finishes the first open check on the active candidate. A passing build with
review findings still needs repair. A locked desktop leaves GUI checks pending.

**When to consider Persistent.** A migration with several independently
testable stages can benefit. A single high-risk fix usually needs ordinary
mode and careful review. Copilot checks capacity and capabilities, then leaves
the choice to you. Plus, Pro and organization accounts use the actual reported
windows and restrictions. A plan change never increases a run budget or changes
your local profile. [How advice works](skill/codex-copilot/references/routing.md#persistent-in-desktop).

## Install or upgrade

The full installation includes three Skill entries, eight managed roles and the CLI. Use Python 3.11+, Codex CLI 0.147.0+ on PATH and a ChatGPT login. Terra needs CLI 0.159.0+ and account access. Each route also checks the required model and effort.

To upgrade, save your local work first. On a clean `main` branch, run `git pull --ff-only` and repeat [Install and check](#2-install-and-check). If Git cannot fast-forward, inspect the branch differences before continuing.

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
| `codex-copilot --version` | Compare with the checkout's `VERSION`. Use `git rev-parse --short HEAD` to identify the exact checkout. |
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

Two [optional recovery routes](skill/codex-copilot/references/execution.md#optional-recovery-contracts) require Green and explicit approval at kickoff. Heavy Terra can share one slot between a verified empty failure and an engineering repair with `--pre-review-recovery` (3/6). L1 can reserve an original-writer repair and reviewer recheck with `--light-review-rework` (2/4). Existing runs keep their limits. The original heavy options remain available below.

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

See the [contribution guide](CONTRIBUTING.md), [local checks](AGENTS.md#verification) and [verification records](docs/verification.md). After integration, verify the commit on `main` and the cross-platform CI results.

## Project milestones

| Date | Milestone | What changed |
| --- | --- | --- |
| 2026-12-14 | [Delivery and recovery](CHANGELOG.md#2026-12-14) | Prioritize open acceptance checks, respect account limits and offer bounded recovery and Persistent advice. |
| 2026-12-14 | [Three Skill entries](CHANGELOG.md#2026-12-14) | Select Plan and Handoff directly and discover project handoffs on first use. |
| 2026-12-14 | [Model checks and recovery](CHANGELOG.md#2026-12-14) | Premium GPT-6.3 Astra, an optional engineering repair and recovery when limiting windows roll over. |
| 2026-12-13 | [Evidence and handoffs](CHANGELOG.md#2026-12-13) | Link requirements to implementation and acceptance, and compare local Git evidence across handoffs. |
| 2026-12-04 | [Review recovery](CHANGELOG.md#2026-12-04) | Recover an existing reserved review after quota returns and optionally gate covered actions on the pending candidate. |
| 2026-12-04 | [Planning and resuming](CHANGELOG.md#2026-12-04) | Draft a Plan + Spec with `$codex-copilot plan <scope>` and resume long Desktop tasks from the next unfinished acceptance condition. |
| 2026-12-03 | [Heavy Desktop rework](CHANGELOG.md#2026-12-03) | One pre-budgeted repair round with the original writer and reviewer in the same run. |
| 2026-11-28 | [1.4.0 source: Desktop task routing](CHANGELOG.md#140---2026-11-28) | Automatic invocation for new copy installs, Terra implementation, and independent heavy planning and review. |
| 2026-11-19 | [1.3.4 source: Upgrade delivery](CHANGELOG.md#134---2026-11-19) | Covers merge, cleanup and local sync, with reload guidance tied to actual changes. |
| 2026-11-19 | [1.3.3 source: Desktop model confirmation](CHANGELOG.md#133---2026-11-19) | Desktop chat shows and confirms the current model recommendation after installation. |
| 2026-11-19 | [1.3.2 source: separate model choice](CHANGELOG.md#132---2026-11-19) | The installer asks before changing the default for new chats. |
| 2026-11-19 | [1.3.1 source: default model migration](CHANGELOG.md#131---2026-11-19) | Installer upgrades the legacy Sol default and concurrent quota checks can safely save their results. |
| 2026-11-18 | [1.3.0 source: GPT-6.2 routing](CHANGELOG.md#130---2026-11-18) | Sol/Astra model refresh, explicit responsibilities and unchanged permission/budget fences. |
| 2026-10-29 | [1.2.0 · Terra routing](CHANGELOG.md#120---2026-10-29) | Task-specific Terra routing, a bounded L1 worker and shared Sol/Terra writer ownership. |
| 2026-10-27 | [Installed launcher controls](https://github.com/EricArcha/Codex-Copilot/commit/2a2366d) | Change implicit-invocation preferences transactionally through the installed launcher. |
| 2026-10-26 | [Explicit startup by default](https://github.com/EricArcha/Codex-Copilot/commit/ad61c51) | Choose implicit invocation during installation; preserve the local choice on upgrade. |
| 2026-10-26 | [Bounded final review](https://github.com/EricArcha/Codex-Copilot/commit/aade150) | One fresh final-review session per run by default; rechecks reuse it within the cumulative budget. |
| 2026-10-07 | [Bounded execution (1.1.0 source)](https://github.com/EricArcha/Codex-Copilot/pull/8) | Durable call budgets, closing reserves, scoped grants and evidence gates for batch model work. |
| 2026-10-05 | [Installation diagnostics (1.0.1 source)](https://github.com/EricArcha/Codex-Copilot/pull/7) | Preserve service-tier preferences; distinguish managed-file integrity, runtime availability and quota failures. |
| 2026-10-02 | [Source version: 1.0.0](CHANGELOG.md#100---2026-10-02) | Compatibility contract, upgrade verification and source checks. |
| 2026-10-02 | Native Windows support | Cross-platform installation, process handling and CI. |
| 2026-09-30 | Standard-route update | Normal development and review moved to GPT-6.1 Sol. |
| 2026-09-25 | Optional measurement | Opt-in local allowance observations and GPT-6 routing. |
| 2026-09-16 | Guided installation | Preview and confirmation for managed installation. |
| 2026-09-12 | Routing profiles | Conservative, balanced and premium routes. |
| 2026-09-07 | Delegation guardrails | Executable dispatch checks and bounded subagent work. |
| 2026-09-05 | Initial foundation | Quota-aware orchestration, managed roles and installation. |

See [CHANGELOG](CHANGELOG.md) for version details.
