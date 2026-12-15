# Codex-Copilot

**Plan · build · review, without burning your allowance.** A small Skill for Codex Desktop that hands the tedious parts to cheap child agents and keeps the thinking with you.

[![CI](https://img.shields.io/github/actions/workflow/status/EricArcha/Codex-Copilot/tests.yml?branch=main&style=flat-square&label=CI)](https://github.com/EricArcha/Codex-Copilot/actions)
[![version](https://img.shields.io/badge/version-2.1.1-blue?style=flat-square)](CHANGELOG.md)
[![python](https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?style=flat-square)](https://openai.com/codex/)
[![dependencies](https://img.shields.io/badge/dependencies-0-3fb950?style=flat-square)](pyproject.toml)
[![license](https://img.shields.io/badge/license-MIT-f59e0b?style=flat-square)](LICENSE)
[![flow](https://img.shields.io/badge/flow-plan%20%E2%86%92%20build%20%E2%86%92%20review-2563eb?style=flat-square)](#how-it-works)
[![简体中文](https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2563eb?style=flat-square)](README.zh-CN.md)

## We fixed the bug. The cat got smarter.

A cat learns to spam the feeder button. Codex-Copilot checks the quota, gives Terra the fix, and asks an independent reviewer what happens at exactly one second.

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/fish-demo/codex-copilot.mp4">
    <img src="videos/fish-demo/preview.gif" width="768" alt="Watch the animated demo. A cat floods the feeder with clicks, Terra adds a cooldown, and a reviewer checks the one-second boundary.">
  </a>
</p>
<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/fish-demo/codex-copilot.mp4"><strong>▶ Watch the 30-second demo with sound</strong></a><br>
  <sub>Animated demo · Chinese on-screen text · MP4 · 18 MB &nbsp;·&nbsp; <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">Original 24-second intro</a></sub>
</p>

## What it gives you

- **A plan before the code.** Small fixes happen right away. Big ones start with a spec you approve, then a step-by-step plan where every step has a runnable check.
- **Cheap hands, one accountable writer.** Luna explores, Terra writes, and one independent reviewer checks a frozen snapshot. Your main chat stays on design and decisions.
- **Honest about allowance.** Before every dispatch it reads your quota. On tight quota, started tasks can continue within budget. New heavy tasks wait. Hard limits stop work with a checkpoint.
- **Progress lives in your repo.** Specs and plans sit in `.codex-copilot/tasks/`, so a new chat can pick up where you left off.

## Install

**Platform support.** Version 2.1.1 supports macOS, Windows and Linux.
After 2.1.1, development will focus exclusively on macOS. Windows and Linux
adaptation is paused. See the [compatibility policy](docs/compatibility.md).

One line. Needs Node.js 18+ (for `npx`), Python 3.11+, and a Codex CLI signed in with your ChatGPT account.

```bash
npx codex-copilot@latest install
```

It shows the plan and asks before changing anything. The files are copied out of the npm cache, so nothing depends on it afterwards. Without Node.js, install from a checkout instead: `git clone https://github.com/EricArcha/Codex-Copilot.git && python3 Codex-Copilot/bin/codex-copilot.py install` (on Windows, `py -3` instead of `python3`).

Then check it, and open a fresh chat in Desktop so the Skills reload:

```bash
codex-copilot doctor --json
```

Look for `"ok": true` and `"installation_state": "complete"`. The installer prints the launcher's full path if your shell cannot find `codex-copilot` yet. It does not change your `PATH` unless you pass `--add-to-path` on Windows, and it never edits settings it does not own.

## Try it

Open a project in Codex Desktop, start a new chat, pick `codex-copilot`, and say what you want:

```text
codex-copilot 修一下导入 CSV 时表头重复会让列错位的问题，补一个回归测试。
```

It classifies the work, shows the plan, and spends only the budget you can see in the task file.

## Three ways in

| Entry | Use it for | Example |
| --- | --- | --- |
| `codex-copilot` | Build, diagnose, verify or review | `codex-copilot 修复 CSV 表头重复，补回归测试。` |
| `codex-copilot-plan` | Plan only — write the spec and plan, change no code | `codex-copilot-plan 设计导入中断后的恢复流程。` |
| `codex-copilot-handoff` | Hand the next chat the decisions and first unfinished check | `codex-copilot-handoff 把这次进度整理成交接。` |

## Commands

Five, and that is on purpose.

| Command | What it does |
| --- | --- |
| `codex-copilot doctor` | Check the install. Start here if a Skill is missing. |
| `codex-copilot status --json` | Show quota windows, the current band, and who reviews. |
| `codex-copilot set review-model auto\|sol\|astra` | Choose the reviewer. `auto` uses Astra on Pro plans, Sol elsewhere. On Business Premium, set `astra` yourself. |
| `codex-copilot install` | Install or upgrade. Run it as `npx codex-copilot@latest install`, or from a checkout. |
| `codex-copilot uninstall` | Remove managed files and restore settings you did not change. |

## How it works

```text
classify  →  plan (spec first if heavy)  →  Terra writes  →  one independent review  →  stop at the caps
```

Every step carries a command you can run yourself. L1 defaults to zero fix rounds. Heavy tasks allow one by default, with the original writer and reviewer. Two consecutive acceptance failures on a step pause the task.

## Small on purpose

- The main Skill and references have a 3,500-word limit. CLI source is capped at 3,000 lines of stdlib Python. Both budgets are enforced in CI, and raising one needs a written reason.
- One writer at a time. Red permits no children. Only a local light fix eligible for self-review with runnable tests and unchanged contracts and shared paths can proceed in the parent.
- No run ledger, no daemon, no API key. Your ChatGPT login and your repo are the state.

## Upgrade and uninstall

Finish or abandon any running 1.x managed task first — it cannot continue under 2.0. Settings migrate on first use, retired roles are removed unless you edited them, and your old `~/.codex-copilot` data stays on disk. Details in [install and troubleshooting](skill/codex-copilot/references/install.md).

Run `npx codex-copilot@latest install` again, or `python3 bin/codex-copilot.py install` from an updated checkout. The first successful quota recording transactionally upgrades the local quota database from v0 to v2, preserving known restrictions separately. Older 2.0.0 readers cannot use v2. Update all copies sharing a state directory. If migration fails, keep the old database, pause dispatch and inspect diagnostics.

Only run the following command to uninstall.

```bash
codex-copilot uninstall
```

## Milestones

| Date | Version | What changed |
| --- | --- | --- |
| 2026-12-15 | **2.1.1** | Installed CLI falls back to a suitable Python; release checks cover npm files. |
| 2026-12-15 | 2.1.0 | One-line install with `npx codex-copilot@latest install`; quota database v2 keeps overlapping limits apart. |
| 2026-12-15 | 2.0.0 | Architecture upgrade: task files replace the run ledger. Commands 18 → 5, roles 8 → 5, Skill text 12k → under 2k words, and the reviewer follows your plan. |
| 2026-11-28 | 1.4.0 | Terra takes everyday implementation; new installs invoke Copilot automatically. |
| 2026-10-29 | 1.2.0 | Bounded Terra implementation sharing one write lock with the parent. |
| 2026-10-02 | 1.0.0 | Compatibility contract, guided install, native Windows support. |
| 2026-09-05 | 0.1 | First release: quota-aware orchestration, managed roles, installer. |

Older detail lives in [CHANGELOG.md](CHANGELOG.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) for repository rules, and [docs/verification.md](docs/verification.md) for what has actually been checked.

## License

[MIT](LICENSE)
