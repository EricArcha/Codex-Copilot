# Codex-Copilot

**Plan · build · review, without burning your allowance.** A small Skill for Codex Desktop that hands the tedious parts to cheap child agents and keeps the thinking with you.

[![CI](https://img.shields.io/github/actions/workflow/status/EricArcha/Codex-Copilot/tests.yml?branch=main&style=flat-square&label=CI)](https://github.com/EricArcha/Codex-Copilot/actions)
[![version](https://img.shields.io/badge/version-3.0.3-blue?style=flat-square)](CHANGELOG.md)
[![python](https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Codex Desktop](https://img.shields.io/badge/Codex-Desktop-412991?style=flat-square)](https://openai.com/codex/)
[![dependencies](https://img.shields.io/badge/dependencies-0-3fb950?style=flat-square)](pyproject.toml)
[![license](https://img.shields.io/badge/license-MIT-f59e0b?style=flat-square)](LICENSE)
[![flow](https://img.shields.io/badge/flow-plan%20%E2%86%92%20build%20%E2%86%92%20review-2563eb?style=flat-square)](#how-it-works)
[![简体中文](https://img.shields.io/badge/Language-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-2563eb?style=flat-square)](README.zh-CN.md)

![You don’t have to fly solo. Earth at night fades into the Codex-Copilot 3.0 title.](https://raw.githubusercontent.com/EricArcha/Codex-Copilot/main/videos/launch-3.0/flight-preview.gif)

## Codex-Copilot 3.0 · The Seat Beside You

Tell Codex what you want to build. Codex-Copilot helps plan the steps, keep an eye on your quota and check the result.

<p align="center">
  <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/launch-3.0/Codex-Copilot-3.0-The-Seat-Beside-You-1080p.mp4"><strong>▶ Watch the 59-second film</strong></a><br>
  <sub>English titles · Music · 1080p MP4 · 41 MB</sub><br>
  <sub><a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/fish-demo/codex-copilot.mp4">30-second cat demo</a> &nbsp;·&nbsp; <a href="https://github.com/EricArcha/Codex-Copilot/raw/refs/heads/main/videos/codex-copilot-demo/exports/codex-copilot-intro-web.mp4">Original 24-second intro</a></sub>
</p>

## What it gives you

- **A plan before the code.** A bounded fix gets a short plan. Design and high-risk work also get a frozen spec. Copilot reuses decisions you already confirmed.
- **One writer at a time.** Your main chat handles small fixes. Luna can explore. An isolated worker can implement and test a bounded step using Astra High or Terra High for low-risk repetition. When engineering review is required, one reviewer checks the combined change against a frozen snapshot.
- **Quota checks before dispatch.** Tight budgets skip optional calls. Red prompts for task approval, with a narrow exception for local fixes. Below 10% requires separate consent. Hard limits always stop work.
- **Progress lives in your repo.** Specs and plans sit in `.codex-copilot/tasks/`, so a new chat can pick up where you left off.

## Install

**Platform support.** Version 2.1.1 supports macOS, Windows and Linux.
After 2.1.1, development will focus exclusively on macOS. Windows and Linux
adaptation is paused. See the [compatibility policy](docs/compatibility.md).

You'll need Python 3.11+ and a Codex CLI signed in with your ChatGPT account. With Node.js 18+ installed, choose one of the following commands.

**npm — latest release**

```bash
npx codex-copilot@latest install
```

**GitHub — `main` branch**

Use this to get changes on `main` before they reach npm. Both commands may install the same version.

```bash
npx EricArcha/Codex-Copilot install
```

<details>
<summary>No Node.js? Install with Git</summary>

Run this in a directory that doesn't already contain a `Codex-Copilot` folder. On Windows, replace `python3` with `py -3`.

```bash
git clone --depth 1 --branch main https://github.com/EricArcha/Codex-Copilot.git && python3 Codex-Copilot/bin/codex-copilot.py install
```

</details>

The installer shows the plan and asks for confirmation before copying files. The installed copy works independently of the npm cache or checkout.

Then check it, and open a fresh chat in Desktop so the Skills reload:

```bash
codex-copilot doctor --json
```

Look for `"ok": true` and `"installation_state": "complete"`. The installer prints the launcher's full path if your shell cannot find `codex-copilot` yet. It does not change your `PATH` unless you pass `--add-to-path` on Windows, and it leaves `config.toml` untouched, including settings from older installations.

## Try it

Open a project in Codex Desktop, start a new chat, pick `codex-copilot`, and say what you want:

```text
codex-copilot 修一下导入 CSV 时表头重复会让列错位的问题，补一个回归测试。
```

If the CSV contract already defines the right column order, this is a bounded L1 repair. A regression in a published version still gets independent review.

## Three ways in

| Entry | Use it for | Example |
| --- | --- | --- |
| `codex-copilot` | Build, diagnose, verify or review | `codex-copilot 修复 CSV 表头重复，补回归测试。` |
| `codex-copilot-plan` | Plan only, with a spec when needed | `codex-copilot-plan 设计导入中断后的恢复流程。` |
| `codex-copilot-handoff` | Hand the next chat the decisions and first unfinished check | `codex-copilot-handoff 把这次进度整理成交接。` |

Copilot checks the plan and the result against your request. For example,
passing a test for one control leaves the rest of a requested page unverified.
It looks for simpler ways to meet the same requirements during the usual review.

A long task may get a handoff suggestion when switching would help and the
next step is safe to resume. Ignoring it lets authorized work continue.
Keep reusable evidence and rollback copies. Finishing a task does not
authorize deleting them.

After discussing a change, use `codex-copilot-plan` to settle open decisions
and save or update the plan. Before switching chats, use
`codex-copilot-handoff` to select the task to resume. In a new chat in the
same checkout, say “continue”. An explicit new goal or named task takes priority.

The only current handoff is `.codex-copilot/handoff.md`. It selects a task
by ID. Progress and the next check live in its plan. The first explicit
handoff saves a previous free-form note in the task archive. When the
Copilot directory exists, discovery stays inside it. It never scans `docs/`.
Copilot archives the whole task on acceptance. Paused work stays open.
Cancellation or replacement is recorded separately and never counts as
acceptance. Discovery is read-only and grants no authority.

## Commands

Five, and that is on purpose.

| Command | What it does |
| --- | --- |
| `codex-copilot doctor` | Check the install. Start here if a Skill is missing. Use `doctor --share --json` for a summary that omits paths, details and quota information. |
| `codex-copilot status --json` | Read the active account live. Show quota windows, the current band, and who reviews. |
| `codex-copilot set review-model auto\|sol\|astra` | With `auto`, Plus, Pro variants and Business (`business`) use Astra. Other or unknown plans use Sol. Manual choices apply to the current account. This command requires live account verification. Old global choices stay on disk but are ignored. Set them again per account. Use `auto` to clear one override. |
| `codex-copilot install` | Install or upgrade. Run it as `npx codex-copilot@latest install`, or from a checkout. |
| `codex-copilot uninstall` | Remove managed files and restore adopted originals. Leave Codex settings unchanged. |

## How it works

| Development level | Example | Work and checks |
| --- | --- | --- |
| L0 | Correct a typo in six guides | Check the text directly. No task files or child calls by default. |
| L1 | Restore Python fallback in the installed launcher | Main writes a short plan, fixes the bug and tests startup. The critical launch path requires independent review. |
| L2 | Change which CSV headers are valid and how errors are reported | Freeze the spec, implement, run integration tests and the full suite, then review. |
| L3 | Change installer rollback to protect concurrent edits | Also verify failure and recovery paths and use the final reviewer. |

A local L1 fix with no review trigger can take **zero child calls**. Shared logic, released regressions, compatibility risk, critical startup or installation paths, and user or repository requirements each trigger review. Main can fix a finding once and return to the same reviewer (two calls total). Repetitive L1 work can go to Terra (one call, two with review). L2/L3 allow four calls including one fix round by the original pair. Two consecutive acceptance failures on a step pause the task.

New plans use the standard archive command to check required steps, goal and engineering results, and matching review trees where required. This checks recorded consistency only. Legacy plans keep their existing format.

**Optional independent design review.** Request it or specify checkpoints in project rules. One standard reviewer covers visual quality and user experience. UI edits alone add no calls. Engineering review keeps its own budget and verdict. Screenshots alone cannot verify interactions.

**Dual design review.** For example, “Use dual design review before delivering the core flow.” Two independent sessions share evidence and judge visuals and experience separately. The main agent merges findings with the same cause and remedy, retaining disagreements and blockers. When both risks are substantial, Copilot may recommend dual review once per checkpoint and explain the extra calls. Without approval the agreed path stands.

Standard review takes one initial call per checkpoint, dual review two. Read-only audits end there. With fixes, each reviewer can recheck once in the original session. New evidence for one reviewer may require only that reviewer. Both recheck affected scopes when the shared candidate changes.

Without a design checkpoint, the main agent checks the affected UI in the rendered result. Small edits get a focused check. Independent reviewers choose risky states and compare appearance and task efficiency against approved designs and user goals. Missing evidence leaves the affected scope open.

**Delivery needs its own authorization.** For example, publishing the launcher fix adds release checks to the same plan. A first publisher grant requires checking the grantee and permissions. Changing the code that enforces trust is L3. See the [workflow and call limits](skill/codex-copilot/SKILL.md).

## Small on purpose

- The main Skill and references have a 3,500-word limit. CLI source is capped at 3,000 lines of stdlib Python. Both budgets are enforced in CI, and raising one needs a written reason.
- One writer at a time. See [quota rules](skill/codex-copilot/SKILL.md#2-read-quota) for authorization and stop conditions.
- No run ledger, no daemon, no API key. Your ChatGPT login and your repo are the state.

## Upgrade and uninstall

If the upgrade flags legacy settings, paste this into a fresh Codex chat after installation.

```text
$codex-copilot 检查并恢复旧版遗留设置
```

Codex checks the evidence and explains the impact first. Choose which settings to restore or keep them all. Only a separate confirmation of the keys and values permits Codex to edit them and verify the result.

**Used Copilot before 2.9?** Even if you already upgraded to 3.0.1, check the installation preview or run `codex-copilot doctor` on macOS. Older versions could set the concurrency limit, default subagent model, reasoning effort and fast mode. Copilot leaves `config.toml` untouched.

Keep the settings you want. To undo a change, restore the previous value manually or remove only a key marked “previously unset” to use the Codex default. The notice omits private strings. If history is incomplete, check your own records before editing.

Version 3 replaces `copilot_terra_worker` with `copilot_worker`. Finish active assignments before upgrading and start a fresh chat afterward. See [role migration](docs/compatibility.md).

Finish or abandon any running 1.x managed task first — it cannot continue under 2.0. Copilot preferences migrate on first use, retired roles are removed unless you edited them, and your old `~/.codex-copilot` data stays on disk. Details in [install and troubleshooting](skill/codex-copilot/references/install.md).

Run `npx codex-copilot@latest install` again, or `python3 bin/codex-copilot.py install` from an updated checkout. The first successful quota recording transactionally upgrades the local quota database from v0 to v2, preserving known restrictions separately. Older 2.0.0 readers cannot use v2. Update all copies sharing a state directory. If migration fails, keep the old database, pause dispatch and inspect diagnostics.

Only run the following command to uninstall.

```bash
codex-copilot uninstall
```

## Milestones

| Date | Version | What changed |
| --- | --- | --- |
| 2027-01-01 | **3.0.3** | Guide legacy settings recovery in Codex after separate user confirmation. |
| 2027-01-01 | **3.0.2** | Flag legacy settings during upgrades and in plain-text diagnostics, including after 3.0.1. |
| 2026-12-31 | **3.0.1** | Compare equivalent actions across screens and trace their callbacks in UI reviews. |
| 2026-12-28 | **3.0.0** | Isolated workers with explicit model selection and focused verification. Finish active assignments before upgrading. |
| 2026-12-28 | **2.9.0** | Install, upgrade and uninstall leave global Codex settings untouched. |
| 2026-12-28 | **2.8.1** | Leave Codex subagent concurrency to the user across install, upgrade and uninstall. Task call budgets stay unchanged. |
| 2026-12-28 | **2.8.0** | Check a risky user path before scaling up. Resume long plans across explicitly selected worktrees and check acceptance records before archive. |
| 2026-12-27 | **2.7.1** | Suggest cleanup once at closeout only when removing temporary files from this task would help. Moving or deleting still requires separate approval. |
| 2026-12-27 | **2.7.0** | Check for missed requirements and unnecessary work, suggest timely handoffs and preserve retest materials. |
| 2026-12-27 | **2.6.0** | Resume the task selected at handoff and archive closed task directories. |
| 2026-12-26 | **2.5.0** | Opt into separate visual and experience reviews at selected checkpoints. |
| 2026-12-26 | **2.4.1** | Check the rendered UI in scope and clarify reference comparisons and evidence gaps. |
| 2026-12-25 | **2.4.0** | Opt into independent design review and keep detailed plans in task files. |
| 2026-12-24 | **2.3.1** | Plan local commits, report pending work at handoff and review before the first commit. |
| 2026-12-23 | **2.3.0** | Live quota checks, account-specific review preferences, task-scoped low-quota consent and default Astra reviews for Plus and Business. |
| 2026-12-19 | **2.2.1** | Shareable diagnostics and local privacy checks. |
| 2026-12-19 | **2.2.0** | Shorter L1 plans, risk-based review and separate delivery checks. |
| 2026-12-15 | 2.1.1 | Installed CLI falls back to a suitable Python; release checks cover npm files. |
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
