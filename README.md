# Codex-Copilot

**Plan · build · review, without burning your allowance.** A small Skill for Codex Desktop that hands the tedious parts to cheap child agents and keeps the thinking with you.

[![CI](https://img.shields.io/github/actions/workflow/status/EricArcha/Codex-Copilot/tests.yml?branch=main&style=flat-square&label=CI)](https://github.com/EricArcha/Codex-Copilot/actions)
[![version](https://img.shields.io/badge/version-2.0.0-blue?style=flat-square)](CHANGELOG.md)
[![python](https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?style=flat-square)](https://openai.com/codex/)
[![dependencies](https://img.shields.io/badge/dependencies-0-3fb950?style=flat-square)](pyproject.toml)
[![license](https://img.shields.io/badge/license-MIT-f59e0b?style=flat-square)](LICENSE)
[![flow](https://img.shields.io/badge/flow-plan%20%E2%86%92%20build%20%E2%86%92%20review-2563eb?style=flat-square)](#how-it-works)
[![简体中文](https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2563eb?style=flat-square)](README.zh-CN.md)

## A 24-second look

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">
    <img src="videos/codex-copilot-demo/exports/codex-copilot-intro.gif" width="800" alt="Codex-Copilot: planning, cheap child agents, one independent review">
  </a>
</p>
<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4"><strong>Watch with sound (MP4)</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-master.mp4">1080p · 60fps</a>
</p>
<p align="center"><sub>Assign work, watch it plan, check the result. The GIF is silent.</sub></p>

## What it gives you

- **A plan before the code.** Small fixes happen right away. Big ones start with a spec you approve, then a step-by-step plan where every step has a runnable check.
- **Cheap hands, one accountable writer.** Luna explores, Terra writes, and one independent reviewer checks a frozen snapshot. Your main chat stays on design and decisions.
- **Honest about allowance.** Before every dispatch it reads your quota. When it gets tight it stops and tells you, instead of leaving a half-finished change behind.
- **Progress lives in your repo.** Specs and plans sit in `.codex-copilot/tasks/`, so a new chat can pick up where you left off.

## Install

One line. Needs Git, Python 3.11+, and a Codex CLI signed in with your ChatGPT account.

```bash
git clone https://github.com/EricArcha/Codex-Copilot.git && python3 Codex-Copilot/bin/codex-copilot.py install
```

On Windows, type `py -3` where the line says `python3`.

Then check it, and open a fresh chat in Desktop so the Skills reload:

```bash
codex-copilot doctor
```

Look for `"ok": true` and `"installation_state": "complete"`. The installer prints the launcher's full path if your shell cannot find `codex-copilot` yet. It does not change your `PATH` unless you pass `--add-to-path`, and it never edits settings it does not own.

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
| `codex-copilot status` | Show quota windows, the current band, and who reviews. |
| `codex-copilot set review-model auto\|sol\|astra` | Choose the reviewer. `auto` uses Astra on Pro plans, Sol elsewhere. On Business Premium, set `astra` yourself. |
| `codex-copilot install` | Install or upgrade from this checkout. |
| `codex-copilot uninstall` | Remove managed files and restore settings you did not change. |

## How it works

```text
classify  →  plan (spec first if heavy)  →  Terra writes  →  one independent review  →  stop at the caps
```

Every step carries a command you can run yourself. Findings turn into one bounded fix round, not an endless loop; when a check fails twice in a row, Copilot stops and asks instead of guessing.

## Small on purpose

- The Skill is about 1,900 words; the CLI is about 2,500 lines of stdlib Python. Both budgets are enforced in CI, and raising one needs a written reason.
- One writer at a time. Reviews are independent, never self-graded.
- No run ledger, no daemon, no API key. Your ChatGPT login and your repo are the state.

## Upgrading from 1.x

Finish or abandon any running 1.x managed task first — it cannot continue under 2.0. Settings migrate on first use, retired roles are removed unless you edited them, and your old `~/.codex-copilot` data stays on disk. Details in [install and troubleshooting](skill/codex-copilot/references/install.md).

```bash
codex-copilot uninstall
```

## Milestones

| Date | Version | What changed |
| --- | --- | --- |
| 2026-12-15 | **2.0.0** | Architecture upgrade: task files replace the run ledger. Commands 18 → 5, roles 8 → 5, Skill text 12k → under 2k words, and the reviewer follows your plan. |
| 2026-11-28 | 1.4.0 | Terra takes everyday implementation; new installs invoke Copilot automatically. |
| 2026-10-29 | 1.2.0 | Bounded Terra implementation sharing one write lock with the parent. |
| 2026-10-02 | 1.0.0 | Compatibility contract, guided install, native Windows support. |
| 2026-09-05 | 0.1 | First release: quota-aware orchestration, managed roles, installer. |

Older detail lives in [CHANGELOG.md](CHANGELOG.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) for repository rules, and [docs/verification.md](docs/verification.md) for what has actually been checked.

## License

[MIT](LICENSE)
