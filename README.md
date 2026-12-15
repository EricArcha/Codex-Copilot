# Codex-Copilot

[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?logo=openai&logoColor=white)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License](https://img.shields.io/badge/License-MIT-f59e0b)](LICENSE)
[![简体中文](https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2563eb)](README.zh-CN.md)

**Plan, implement and review changes in Codex Desktop.** Copilot classifies the request, writes the task files, sends one cheap writer and then one independent reviewer. When your quota runs low, it stops before spending more.

[Quick start](#quick-start) · [Skill entries](#start-in-desktop) · [Changelog](CHANGELOG.md) · [Compatibility](docs/compatibility.md)

## Project demo

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">
    <img src="videos/codex-copilot-demo/exports/codex-copilot-intro.gif" width="800" alt="Codex-Copilot workflow: quota-aware planning, one writer and independent review">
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

You'll need Git, Python 3.11+, Codex Desktop signed in with ChatGPT, and a Codex CLI on PATH (`codex --version`). The GPT-6.3 Astra reviewer needs Codex CLI 0.177.1 or newer. Run the following in a terminal or PowerShell. Already have a checkout? Open its directory and follow the [upgrade steps](#install-or-upgrade).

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

Look for `"installation_state": "complete"` to confirm the files and settings are in place, and check the top-level `"ok": true`. If `chatgpt_login` failed, run `codex login`, sign in with ChatGPT and repeat the last command. For other issues, see [install, upgrade and troubleshooting](skill/codex-copilot/references/install.md).

### 3. Try it in your own project

In Codex Desktop, open the project you want to work on and start a new chat. Find `codex-copilot-plan` in the Skill picker, select it and try this prompt.

```text
@codex-copilot-plan Plan a dark mode for this project. List the files to change and how to check the result. Leave the code untouched.
```

A light task gets one file, `.codex-copilot/tasks/<task-id>/plan.md`. A heavy task gets a frozen `spec.md` plus `plan.md` in the same place. Chat shows a summary; the files hold the steps and acceptance commands. Planning never starts implementation, staging, commits or pushes.

Once you're happy with the plan, use the main entry to request implementation. If the entry is missing, check the installation result, try a fresh chat and reload Desktop if needed.

## Start in Desktop

Search for `codex-copilot` in the Desktop Skill picker after full installation. Three entries share the same workflow.

| Entry | Purpose | Example |
| --- | --- | --- |
| `@codex-copilot` | Implement, diagnose, verify or review | `@codex-copilot Fix duplicate CSV headers and add a regression test.` |
| `@codex-copilot-plan` | Write the task files and acceptance steps before implementation | `@codex-copilot-plan Design resumable imports.` |
| `@codex-copilot-handoff` | Capture decisions, evidence and unfinished checks for the next chat | `@codex-copilot-handoff Save a project handoff for the next chat.` |

On first use in a project chat, Copilot runs a read-only check for an existing handoff or task record. One record is background only; with several records it lists paths and asks only if the choice matters. The current request stays in control. See [first-use handoff check](skill/codex-copilot/references/task-files.md#first-use-handoff-check).

Clients that use `$` keep working with `$codex-copilot plan`, `$codex-copilot handoff` and `$codex-copilot resume`. Only the main entry can be invoked automatically; both shortcuts need explicit selection.

## How it works

1. **Classify.** Ordinary questions and micro-edits are done directly. A light task is local and objectively checkable. A heavy task touches several files or modules, changes an interface or config format, migrates data, or leaves more than one viable approach. L3 is always heavy.
2. **Write the task files.** The main thread plans. Light tasks get `plan.md`; heavy tasks get a `spec.md` the user confirms and freezes, then `plan.md`. Only the main agent writes these files.
3. **Dispatch.** `copilot_scout` (Luna High) explores without writing. `copilot_terra_worker` (Terra High) writes one step at a time. One independent reviewer checks the result: `copilot_reviewer` (Sol High), or the Astra roles when the review model selects them.
4. **Fix at most three rounds.** A light task runs a writer and a reviewer. A heavy task adds one default fix round, one writer call plus one reviewer recheck.
5. **Stop on quota.** Before each dispatch Copilot reads `status --json` and reads the band as enough, tight or stop. On tight it finishes only the budget already approved in the plan; on stop it dispatches nothing.

The review model is a preference: `codex-copilot set review-model auto|sol|astra`. `auto` uses Astra on Pro plans and Sol on other plans. `status --json` reports the roles to use, so the workflow never guesses.

## Command reference

| Command | What it does |
| --- | --- |
| `codex-copilot install [--dry-run] [--yes]` | Install the three Skills, five agent roles, CLI and managed settings. The preview lists every change. |
| `codex-copilot uninstall [--dry-run]` | Remove managed artifacts and restore the settings Copilot changed, unless you changed them afterwards. |
| `codex-copilot doctor [--skip-quota] [--json]` | Check installation, configuration and (by default) quota. `installation_state` is `complete`, `incomplete` or `skill-only`. |
| `codex-copilot status [--json] [--refresh]` | Read the current quota windows and the resulting band. `--refresh` requests one live read. |
| `codex-copilot set review-model [auto\|sol\|astra]` | Show or change the review model preference. |

`codex-copilot --version` prints the product version.

```bash
codex-copilot doctor --skip-quota --json
codex-copilot status --json
codex-copilot set review-model auto
```

## Install or upgrade

A full installation includes three Skill entries, five managed roles and the CLI. Copy mode needs no administrator rights. Repeating the install from the same commit reports no changes. Open a fresh chat afterward so Desktop reloads the Skills.

To upgrade, finish or abandon any running 1.x managed run first; 2.0 cannot continue it. Then save your local work, run `git pull --ff-only` on `main` and repeat [Install and check](#2-install-and-check).

- `~/.codex-copilot/execution.sqlite3` stays on disk, untouched and unused.
- `profile.json` migrates once to `settings.json`: `premium` → astra, `conservative` → sol, `balanced` → auto. The old file is kept.
- Retired roles are removed unless you edited them; edited files are kept with a notice.
- The installer no longer manages `features.multi_agent`; an upgrade leaves that key as it is, and uninstall restores what Copilot changed unless you changed it afterwards.
- Removed commands: `launch`, `default-model`, `profile`, `run`, `grant`, `model exec`, `measure`, `metrics`, `trace`, `release-check`.

Install modes: **copy** snapshots the source; **symlink** follows working-tree edits and suits a trusted checkout; **Skill only** installs the main entry without roles, CLI or settings:

```bash
npx skills add EricArcha/Codex-Copilot --skill codex-copilot -g --copy -y
```

## Settings and removal

Keep the restoration records in `~/.codex-copilot`. Preview removal first.

```bash
codex-copilot uninstall --dry-run
codex-copilot uninstall
```

Uninstall restores the settings Copilot changed, including retired 1.x keys, unless you changed them afterwards (your `service_tier` is never touched); files you modified are preserved with a recovery manifest. See [install, upgrade and troubleshooting](skill/codex-copilot/references/install.md) for conflicts, custom directories and rollback.

## Contributing

See the [contribution guide](CONTRIBUTING.md), [local checks](AGENTS.md#verification) and [verification records](docs/verification.md). After integration, verify the commit on `main` and the cross-platform CI results.

## Project milestones

| Date | Milestone | What changed |
| --- | --- | --- |
| 2026-12-15 | [2.0.0](CHANGELOG.md#200---2026-12-15) | Task-file-driven workflow, five commands and five roles, per-window quota thresholds and a selectable review model. |
| 2026-12-14 | [1.5.0](CHANGELOG.md#150---2026-12-14) | Project task records, quota and verdict protection, and workflow-aware Persistent advice. |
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
