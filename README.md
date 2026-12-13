# Codex-Copilot

[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?logo=openai&logoColor=white)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License](https://img.shields.io/badge/License-MIT-f59e0b)](LICENSE)
[![简体中文](https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2563eb)](README.zh-CN.md)

**A friendly air-traffic controller for big Codex tasks.** It helps Codex decide what deserves a subagent, what should stay focused, and when to save tokens for the final check.

> Made for **Codex Desktop** on Windows, macOS and Linux. Requires Python 3.11+ and Codex CLI 0.147.0+.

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

## Current source version: 1.4.0

Source 1.4.0 classifies Desktop tasks before checking quota, defaults to a Terra writer for bounded fixes, and reserves independent planning and review for heavy work. Published packages and tags are listed in [GitHub Releases](https://github.com/EricArcha/Codex-Copilot/releases).

Codex-Copilot 1.0.0 establishes stable installation, CLI/JSON compatibility and release boundaries. The GitHub Release has been withdrawn; the source version and tag remain available. See [CHANGELOG](CHANGELOG.md), [compatibility](docs/compatibility.md), [release policy](docs/releasing.md) and [contributing](CONTRIBUTING.md).

**Terra High** writes bounded changes, **Luna High** handles focused read-only discovery, **Sol High** handles independent planning and review, and **Astra High** is the explicit Premium L3 reviewer. Terra requires Codex CLI 0.159.0+ and account access. Parent-model recommendations leave Desktop model selection with the user.

For example, use `$codex-copilot handoff` to capture decisions and the next unfinished acceptance check, then `$codex-copilot resume` in the original thread and run after verifying the candidate and authorization. A new chat receives context only; records stay in chat unless you request project Markdown. See the [handoff and Git evidence guide](skill/codex-copilot/references/context.md#explicit-handoff-and-project-records).

## Project milestones

Newest first. Source-version milestones are distinguished from published releases;
0.1.x were source versions, not tagged GitHub releases.

| Date | Milestone | What changed |
| --- | --- | --- |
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

## Start in 30 seconds

Want to try the Skill with **zero settings changes**? Install just the instructions:

```bash
npx skills add EricArcha/Codex-Copilot --skill codex-copilot -g --copy -y
```

Then ask Codex:

```text
$codex-copilot help me build this feature end to end.
```

That is it. No agents, CLI files, or Codex settings are added.

Skill-only provides workflow instructions. Actual CLI quota reads, managed roles and the executable delegation gate require the full installation below.

## Want the full cockpit?

New copy installations enable automatic invocation. Ordinary questions and eligible micro-edits exit before quota queries or run state. Use `$codex-copilot` explicitly or change the setting with `codex-copilot install --implicit-invocation on|off`. Upgrades preserve the recorded choice, legacy manifests without a choice default to off, and symlink installs use explicit invocation. Check the setting with `codex-copilot doctor --json`.

The optional full install adds eight custom agents, the `codex-copilot` command, and a few managed Codex settings for multi-agent work. Copy mode is the default and needs no administrator rights. On macOS/Linux:

```bash
git clone --branch v1.2.0 https://github.com/EricArcha/Codex-Copilot.git
cd Codex-Copilot
./bin/codex-copilot install --dry-run  # look first
./bin/codex-copilot install            # confirm in the terminal
```

On Windows PowerShell:

```powershell
git clone --branch v1.2.0 https://github.com/EricArcha/Codex-Copilot.git
cd Codex-Copilot
.\bin\codex-copilot.cmd install --dry-run
.\bin\codex-copilot.cmd install
& "$HOME\.local\bin\codex-copilot.cmd" doctor --json
```

The Windows launcher discovers `py -3` or `python`; no version-specific interpreter path is embedded. Keep a Python 3.11+ installation available. Codex is discovered on PATH; native executables and standard npm wrappers with Node/the adjacent JS entry are supported. Quote shell metacharacters in arguments.

Default installation does not edit PATH. Use the displayed full launcher path, or set `$env:PATH = "$HOME\.local\bin;$env:PATH"` for a PowerShell session. Add `--add-to-path` to both preview and install to manage persistent **Windows user PATH** explicitly; open a new terminal afterward. It never changes system PATH. Configure your shell PATH yourself on macOS/Linux.

An existing `$CODEX_HOME/skills/codex-copilot` registration is reused; otherwise the default is `~/.agents/skills`. Verified current/known release instructions can be backed up and adopted. Unknown files, edited managed artifacts and duplicate registrations block installation. Resolve conflicts after backing them up. `CODEX_COPILOT_SKILLS_HOME`, `CODEX_COPILOT_BIN_DIR`, `CODEX_COPILOT_SHARE_DIR` and `CODEX_COPILOT_STATE_DIR` override their respective locations; `CODEX_HOME` selects Codex configuration. Custom runtime locations are supported. Uninstall before changing configuration/Skill directories or a bin directory with owned persistent PATH; resolve any restored original Skill registration before moving it.

Before changing anything, the installer shows every file action and managed setting. For scripts or CI, review the dry run and add `--yes` to confirm.

<details>
<summary>Which Codex settings change?</summary>

- Enable multi-agent work
- Allow up to 3 concurrent subagent tasks
- Set the managed subagent default (`gpt-6-luna`, High reasoning)
- After installation, Desktop chat offers the current recommendation as the default for new chats and waits for a separate decision. The interactive terminal also offers this choice.
- Preserve your service-tier preference; keep fast mode disabled by managed policy

The original values are recorded for safe restoration.
</details>

## What happens inside?

```text
Understand the task → choose the smallest useful team → protect the token budget → verify independently → ship with evidence
```

Codex-Copilot is intentionally a little stubborn: it would rather finish one well-checked change than send a crowd of agents chasing tiny edits.

## Remove it safely

Use this when you want to uninstall the complete workflow:

```bash
codex-copilot uninstall
```

Preview with `uninstall --dry-run`. Uninstall removes unchanged managed artifacts and restores a setting only while it still equals the installed value. An unchanged adopted Skill is restored from backup. Modified artifacts remain with a recovery manifest; resolve them and rerun uninstall from a source checkout. Backups and measurement records are retained.

**Deleting `~/.agents/skills/codex-copilot` by hand only removes the Skill. It does not restore Codex settings.** Run `codex-copilot uninstall` instead. If that command is gone too, clone this repository again and run:

```bash
./bin/codex-copilot uninstall
```

On Windows use `.\bin\codex-copilot.cmd uninstall`. Upgrade by updating the source checkout and using the same platform's `install --dry-run` and `install` commands. Upgrades preserve the original restoration records. Unique backups and staging allow rollback on caught errors; file locks may also prevent rollback, in which case preserve the reported backup directory and recover from its `recovery.json`. An interrupted process may require manual recovery.

Keep `~/.codex-copilot` until recovery is finished—it contains the safe, per-setting restoration record.

`doctor --json` distinguishes `skill-only`, `complete` and `incomplete` installations. It checks configuration and artifacts, but installed agent files do not prove runtime model entitlement. Quota errors use a recent successful cache only within the existing TTL; otherwise the route is `unknown`. Reads time out and reap their subprocess. See the [installation reference](skill/codex-copilot/references/installation.md) for recovery and platform commands.

## Handy commands

```bash
codex-copilot doctor       # Is everything ready?
codex-copilot status       # How much allowance is left?
codex-copilot profile show # Which routing style is active?
codex-copilot measure status # Is optional allowance measurement on?
codex-copilot measure on     # Opt in to task-level measurement
codex-copilot measure off    # Stop new automatic measurement
```

Allowance measurement is off by default. New installs and upgrades show the one-time opt-in command; enabling it once persists locally. When enabled, a skill task briefly notes that recording is on, reuses its start quota check, and makes at most one extra read at completion. Turning it off preserves prior records. Percentages are observations, not exact bills or proven savings. Codex-Copilot never redeems usage reset credits. Its GPT-6 routing uses Luna for focused exploration, GPT-6.2 Sol for standard coding and review, and Astra only for premium L3 work. It keeps local routing notes private: no prompts, code, command output, or raw project paths are stored.

## For contributors

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

PowerShell: `$env:PYTHONPATH = 'src'`, then `python -m unittest discover -s tests -v`. Also run the Skill Creator `quick_validate.py` as specified in [AGENTS.md](AGENTS.md). Product code uses only the standard library; PyYAML is only for the external validator. CI covers Python 3.11–3.14 on all three platforms. Symlink tests probe actual capability; ordinary-user Windows copy installation remains fully tested.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the maintainer integration paths and [verification evidence](docs/verification.md) for local results and links to CI.


## Verify and upgrade

For an existing source checkout, preserve local work and select the intended release tag or reviewed source revision. Preview and apply the installation. When the installer reports a Desktop reload requirement, restart the app and open a fresh chat to verify the affected behavior. Check that `codex-copilot --version` matches the selected source's `VERSION` and that `doctor --json` reports `complete`. Use the displayed launcher path if it is absent from PATH.

`status --refresh --json` must return real windows with source=app-server. A complete installation alone does not certify live quota or model access. For permission/state errors use command-scoped host-approved execution described in [quota access](skill/codex-copilot/references/quota.md). Unknown is temporary degradation; Desktop percentages do not replace the executable gate. A live cache-write warning preserves the observation but state access must be resolved before trace-writing commands.

Detailed platform, upgrade, conflict and recovery instructions: [installation reference](skill/codex-copilot/references/installation.md).

## Bounded execution (1.1.0)

Runs now use explicit total-call budgets, closing reserves and finite route grants. Native follow-ups and model evaluation turns share durable authorization state; logs and measurement do not authorize work. Batch generation requires offline, smoke and paired-scoring evidence gates. See the [execution guide](skill/codex-copilot/references/execution.md) and [compatibility contract](docs/compatibility.md). `release-check --json` verifies project-local commit identity. Desktop parent usage and exact account cost remain outside hard enforcement.
